// Ensambla SQL localmente. Solo usa módulos de Node; no ejecuta SQL ni se conecta a Internet.
import { readFileSync, mkdirSync, writeFileSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  TABLES, literal, dollarQuote, declarations, targetGuard, markerGuard,
  structureGuard, emptyGuard, lockTables, countsQuery, revokeApiAccess,
} from './supabase-sql.mjs'

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
export const INPUTS = {
  schema: 'database/migrations/001_create_schema.sql',
  integrity: 'database/migrations/002_integrity_rules.sql',
  seed: 'database/seeds/001_demo_data.sql',
  suite1: 'database/tests/001_integrity.sql',
  suite2: 'database/tests/002_seed_reproducibility.sql',
  auth: 'database/supabase/001_auth_references.sql',
}

export const normalize = text => text.replaceAll('\r\n', '\n')
const sha256 = text => createHash('sha256').update(text).digest('hex')

export function loadSources() {
  return Object.fromEntries(Object.entries(INPUTS).map(([key, path]) => [
    key, normalize(readFileSync(resolve(ROOT, path), 'utf8')),
  ]))
}

export function validateOptions(options) {
  if (!/^[a-z0-9]{12,64}$/.test(options.projectRef ?? '')) {
    throw new Error('Usar solo la referencia pública del proyecto, no URL ni credenciales')
  }
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(options.validationId ?? '')) {
    throw new Error('validation-id debe ser un UUID local, no secreto')
  }
}

export function stripTransaction(text) {
  const sql = normalize(text)
  if ((sql.match(/^BEGIN;$/gm) ?? []).length !== 1 ||
      (sql.match(/^COMMIT;$/gm) ?? []).length !== 1) {
    throw new Error('Cambió la envoltura de una migración; revisar manualmente')
  }
  return sql.replace(/^BEGIN;\n/m, '').replace(/^COMMIT;\s*$/m, '').trim()
}

export function expandSuite(text, seed, expected) {
  const sql = normalize(text)
  const start = sql.indexOf('\nBEGIN;\n')
  const end = sql.lastIndexOf('\nROLLBACK;')
  const prefix = sql.slice(0, start)
  if (start < 0 || end < start ||
      !prefix.includes("current_database() = 'aquasmart_test'") ||
      !prefix.includes('aquasmart_test_authorized')) {
    throw new Error('Faltan las guardas locales originales; no generar')
  }
  const body = sql.slice(start + '\nBEGIN;\n'.length, end)
    .replace(/^\\ir \.\.\/seeds\/001_demo_data\.sql$/gm, () => seed.trim())
  if (/^\\/m.test(body) || /^\s*(COMMIT|ROLLBACK|BEGIN|START TRANSACTION);/m.test(
    body.replace(/\$\$[\s\S]*?\$\$/g, '').replace(/--[^\n]*/g, ''))) {
    throw new Error('Metacomando o control de transacción inesperado en suite')
  }
  if ((body.match(/SELECT pg_temp\.(assert_true|expect_failure)\(/g) ?? []).length !== expected) {
    throw new Error('Cambió el número de comprobaciones; no reducir cobertura')
  }
  return body.trim()
}

function header(options, digest, purpose) {
  return `-- GENERADO LOCALMENTE: ${purpose}
-- Proyecto previsto: aquasmart-validation / ${options.projectRef}
-- Validation ID: ${options.validationId}
-- Fuentes SHA-256: ${digest}
-- No ejecutar sin autorización específica y cotejar la referencia con la URL del panel.
-- La marca del esquema es una etiqueta administrativa, no prueba criptográfica del proveedor.

`
}

function doBlock(declare, body, tag) {
  return 'DO ' + dollarQuote('DECLARE\n' + declare + '\nBEGIN\n' + body + '\nEND;\n', tag) + ';\n'
}

function rollbackSuite(body, count, variable, tag, sentinel) {
  return `
    BEGIN
        EXECUTE ${dollarQuote(body, tag)};
        EXECUTE 'SELECT count(*) FROM pg_temp.test_results' INTO ${variable};
        IF ${variable} <> ${count} THEN
            RAISE EXCEPTION 'Conteo de suite incorrecto; no emitir éxito';
        END IF;
        -- Solo se captura este código al completar la suite. Revierte TODO su bloque.
        RAISE EXCEPTION USING ERRCODE = '${sentinel}', MESSAGE = 'Reversión intencional de fixtures';
    EXCEPTION WHEN SQLSTATE '${sentinel}' THEN
        NULL;
    END;
${emptyGuard()}
`
}

export function buildBundle(options, sources = loadSources()) {
  validateOptions(options)
  const hashes = Object.fromEntries(Object.entries(INPUTS).map(([key, path]) => [path, sha256(sources[key])]))
  const digest = sha256(JSON.stringify(hashes))
  const triggerNames = [...sources.integrity.matchAll(/CREATE (?:CONSTRAINT )?TRIGGER (\w+)/g)].map(m => m[1])
  if (triggerNames.length !== 13) throw new Error('Cambió el inventario de triggers; revisar')
  const suite1 = expandSuite(sources.suite1, sources.seed, 60)
  const suite2 = expandSuite(sources.suite2, sources.seed, 9)
  const marker = {
    purpose: 'aquasmart-validation-only', project_ref: options.projectRef,
    validation_id: options.validationId, source_digest: digest, validated_checks: 0,
  }
  const commonDeclarations = declarations(options)
  const readyGuard = targetGuard() + markerGuard(digest) + structureGuard(triggerNames)
  const apply = header(options, digest, 'instalación atómica de las dos migraciones') +
    'BEGIN;\nSET LOCAL lock_timeout = \'5s\';\n' +
    doBlock(commonDeclarations, targetGuard() + `
    IF to_regnamespace('aquasmart') IS NOT NULL THEN
        RAISE EXCEPTION 'El esquema ya existe: no reaplicar ni borrar';
    END IF;
`, 'aq_fresh') +
    stripTransaction(sources.schema) + '\n' + stripTransaction(sources.integrity) + '\n' +
    revokeApiAccess() +
    'COMMENT ON SCHEMA aquasmart IS ' + literal(JSON.stringify(marker)) + ';\n' +
    doBlock(commonDeclarations, readyGuard + emptyGuard(), 'aq_installed') +
    'COMMIT;\nSELECT \'MIGRATIONS_APPLIED\' AS result FROM pg_namespace\n' +
    "WHERE nspname = 'aquasmart' AND obj_description(oid, 'pg_namespace')::jsonb = " +
    literal(JSON.stringify(marker)) + '::jsonb;\n'
  const functionBody = `DECLARE
${commonDeclarations}
    v_integrity integer := 0;
    v_reproducibility integer := 0;
    v_run uuid := gen_random_uuid();
BEGIN
${readyGuard}
${lockTables()}
${emptyGuard()}
${rollbackSuite(suite1, 60, 'v_integrity', 'aq_suite_integrity', 'ZV001')}
${rollbackSuite(suite2, 9, 'v_reproducibility', 'aq_suite_repro', 'ZV002')}
    v_marker := v_marker || jsonb_build_object(
        'validated_checks', v_integrity + v_reproducibility,
        'validated_at', clock_timestamp(), 'last_run_id', v_run);
    EXECUTE format('COMMENT ON SCHEMA aquasmart IS %L', v_marker::text);
    RETURN QUERY SELECT v_integrity, v_reproducibility,
        v_integrity + v_reproducibility, true, v_run;
END;
`
  const checks = header(options, digest, '69 comprobaciones, subtransacciones y salida visible') + `
-- pg_temp solo existe en esta sesión. No crea RPC ni funciones permanentes de aplicación.
CREATE TEMP TABLE IF NOT EXISTS aquasmart_runner_session (unused boolean) ON COMMIT DROP;
CREATE OR REPLACE FUNCTION pg_temp.run_aquasmart_validation()
RETURNS TABLE (integrity_passed integer, reproducibility_passed integer,
               total_passed integer, fixtures_rolled_back boolean, run_id uuid)
LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, aquasmart
SET lock_timeout = '5s'
AS ${dollarQuote(functionBody, 'aq_runner')};
REVOKE ALL ON FUNCTION pg_temp.run_aquasmart_validation() FROM PUBLIC;
-- Ejecutar el archivo COMPLETO en una sola solicitud; la última sentencia devuelve la evidencia.
SELECT * FROM pg_temp.run_aquasmart_validation();
`
  const seed = header(options, digest, 'carga opcional persistente, solo tras aprobar 69 checks') +
    'BEGIN;\nSET LOCAL lock_timeout = \'5s\';\n' +
    doBlock(commonDeclarations, readyGuard + lockTables() + emptyGuard() + `
    IF v_marker->>'validated_checks' IS DISTINCT FROM '69' THEN
        RAISE EXCEPTION 'Primero ejecutar las 69 comprobaciones y revisar su resultado';
    END IF;
`, 'aq_seed_guard') + sources.seed +
    '\nSET CONSTRAINTS ALL IMMEDIATE;\nCOMMIT;\n' + countsQuery()
  return {
    files: {
      '01_apply_migrations.sql': apply,
      '02_run_checks.sql': checks,
      '03_seed_demo.sql': seed,
    },
    manifest: {
      project_ref: options.projectRef, validation_id: options.validationId,
      source_digest: digest, expected_checks: { integrity: 60, reproducibility: 9 },
      source_hashes: hashes,
    },
  }
}

export function main(args) {
  if (args.length !== 4 || args[0] !== '--project-ref' || args[2] !== '--validation-id') {
    throw new Error('Uso: node database/tools/build_supabase_runner.mjs --project-ref REF_PUBLICA --validation-id UUID')
  }
  const bundle = buildBundle({ projectRef: args[1], validationId: args[3] })
  const output = resolve(ROOT, 'database/supabase/generated')
  if (existsSync(output)) throw new Error('La carpeta generated ya existe: preservar y revisar; no sobrescribir automáticamente')
  mkdirSync(output, { recursive: true })
  for (const [name, content] of Object.entries(bundle.files)) {
    writeFileSync(resolve(output, name), content, { encoding: 'utf8', flag: 'wx' })
  }
  writeFileSync(resolve(output, 'manifest.json'), JSON.stringify(bundle.manifest, null, 2) + '\n', { flag: 'wx' })
  console.log('Generación LOCAL terminada. No se ejecutó SQL ni se abrió una conexión.')
  console.log('Archivos en database/supabase/generated. Confirmaciones permanecen bloqueadas.')
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { main(process.argv.slice(2)) }
  catch (error) { console.error(error.message); process.exitCode = 1 }
}
