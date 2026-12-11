// Verifican el generador y sus guardas. NO ejecutan PostgreSQL ni conexiones remotas.
import test from 'node:test'
import assert from 'node:assert/strict'
import {
  buildBundle, loadSources, expandSuite, stripTransaction, validateOptions, main,
} from './build_supabase_runner.mjs'
import { dollarQuote } from './supabase-sql.mjs'

const options = {
  projectRef: 'edetpdjblacfooheyvsa',
  validationId: 'd9428888-122b-4b8e-bf5c-67b5386d98bb',
}
const sources = loadSources()
const bundle = buildBundle(options, sources)
const checks = bundle.files['02_run_checks.sql']

test('ensambla tres operaciones y un manifiesto con las 69 comprobaciones', () => {
  assert.equal(Object.keys(bundle.files).length, 3)
  assert.deepEqual(bundle.manifest.expected_checks, { integrity: 60, reproducibility: 9 })
  assert.equal(Object.keys(bundle.manifest.source_hashes).length, 6)
})

test('conserva todas las llamadas de comprobación de las fuentes', () => {
  const calls = text => [...text.matchAll(/SELECT pg_temp\.(assert_true|expect_failure)\(/g)].length
  assert.equal(calls(sources.suite1), 60)
  assert.equal(calls(sources.suite2), 9)
  assert.equal(calls(checks), 69)
  for (const suite of [sources.suite1, sources.suite2]) {
    const failures = [...suite.matchAll(/\$test\$([\s\S]*?)\$test\$/g)]
    for (const failure of failures) assert.ok(checks.includes(failure[0]))
  }
})

test('incluye el cuerpo original expandido sin traducir ni reducir aserciones', () => {
  assert.ok(checks.includes(expandSuite(sources.suite1, sources.seed, 60)))
  const repro = expandSuite(sources.suite2, sources.seed, 9)
  assert.ok(checks.includes(repro))
  assert.equal(repro.split(sources.seed.trim()).length - 1, 2)
})

test('rechaza referencia que sea URL, credencial o inyección SQL', () => {
  for (const projectRef of ['https://example.com', "postgres'; DROP SCHEMA public;", 'user:password@host']) {
    assert.throws(() => validateOptions({ ...options, projectRef }))
  }
})

test('rechaza validation-id inválido', () => {
  assert.throws(() => validateOptions({ ...options, validationId: "x'; SELECT 1" }))
})

test('no acepta fuentes sin las guardas locales que debe preservar', () => {
  assert.throws(() => expandSuite(sources.suite1.replaceAll('aquasmart_test_authorized', 'removed'), sources.seed, 60))
})

test('rechaza metacomandos o includes nuevos no revisados', () => {
  assert.throws(() => expandSuite(sources.suite1.replace(
    '\\ir ../seeds/001_demo_data.sql', '\\ir unreviewed.sql',
  ), sources.seed, 60))
})

test('rechaza perder una comprobación', () => {
  assert.throws(() => expandSuite(sources.suite1.replace(
    'SELECT pg_temp.assert_true(', 'SELECT pg_temp.removed(',
  ), sources.seed, 60))
})

test('no permite transacciones adicionales en migraciones', () => {
  assert.throws(() => stripTransaction(sources.schema + '\nCOMMIT;\n'))
})

test('genera todas las operaciones bloqueadas hasta confirmar externamente el destino', () => {
  for (const sql of Object.values(bundle.files)) {
    assert.match(sql, /confirmed_project_ref text := 'RETYPE_PROJECT_REF_HERE'/)
    assert.match(sql, /confirmed_disposable boolean := false/)
    assert.match(sql, /current_database\(\) <> 'postgres'/)
    assert.match(sql, /current_user <> 'postgres'/)
  }
})

test('la validación exige marca, fuentes, ocho tablas vacías, triggers, RLS y permisos', () => {
  for (const token of [
    bundle.manifest.source_digest, options.validationId, 'aquasmart-validation-only',
    'Las relaciones no coinciden', 'ACCESS EXCLUSIVE MODE', 'v_rows <> 0',
    'NOT c.relrowsecurity', 'session_replication_role', 'convalidated',
    "t.tgenabled IN ('O', 'A')", 'has_schema_privilege', 'has_table_privilege',
    'has_any_column_privilege', 'has_function_privilege',
  ]) assert.ok(checks.includes(token), token)
})

test('las suites revierten sus bloques y solo después producen un resultado', () => {
  assert.match(checks, /EXCEPTION WHEN SQLSTATE 'ZV001'/)
  assert.match(checks, /EXCEPTION WHEN SQLSTATE 'ZV002'/)
  assert.match(checks, /CREATE OR REPLACE FUNCTION pg_temp\.run_aquasmart_validation/)
  assert.ok(checks.trim().endsWith('SELECT * FROM pg_temp.run_aquasmart_validation();'))
  assert.doesNotMatch(checks, /^\s*(COMMIT|ROLLBACK);/m)
  assert.doesNotMatch(checks, /^\\/m)
})

test('la carga persistente exige validación y no elude tablas con datos', () => {
  const seed = bundle.files['03_seed_demo.sql']
  assert.match(seed, /validated_checks' IS DISTINCT FROM '69'/)
  assert.match(seed, /v_rows <> 0/)
  assert.match(seed, /SET CONSTRAINTS ALL IMMEDIATE/)
})

test('la generación es determinista y no modifica las fuentes', () => {
  assert.deepEqual(buildBundle(options, sources), bundle)
  assert.deepEqual(loadSources(), sources)
  assert.doesNotMatch(bundle.files['01_apply_migrations.sql'], /incidents_reporter_auth_fk/)
})

test('rechaza colisiones de delimitadores e invocaciones incompletas', () => {
  assert.throws(() => dollarQuote('bad $aq_runner$ body', 'aq_runner'))
  assert.throws(() => main([]))
})
