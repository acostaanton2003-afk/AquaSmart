// Plantillas SQL: no abren conexiones ni contienen credenciales.
export const TABLES = [
  'residentials', 'sectors', 'tanks', 'sensors',
  'sensor_readings', 'incidents', 'incident_events', 'alerts',
]
export const COUNTS = [1, 3, 3, 9, 48, 3, 6, 3]

export function literal(value) {
  return "'" + value.replaceAll("'", "''") + "'"
}

export function dollarQuote(value, tag) {
  const delimiter = '$' + tag + '$'
  if (value.includes(delimiter)) throw new Error('Colisión de delimitador SQL: ' + tag)
  return delimiter + value + delimiter
}

const textArray = values => 'ARRAY[' + values.map(literal).join(', ') + ']::text[]'

export function declarations(options) {
  return `
    -- Reescribir la referencia mirando la URL del panel; confirmar solo tras autorización.
    confirmed_project_ref text := 'RETYPE_PROJECT_REF_HERE';
    confirmed_disposable boolean := false;
    expected_project_ref constant text := ${literal(options.projectRef)};
    expected_validation_id constant text := ${literal(options.validationId)};
    v_marker jsonb;
    v_table text;
    v_rows bigint;
`
}

export function targetGuard() {
  return `
    IF NOT confirmed_disposable OR confirmed_project_ref <> expected_project_ref THEN
        RAISE EXCEPTION 'Confirmar referencia del panel y destino desechable';
    END IF;
    IF current_database() <> 'postgres' OR current_user <> 'postgres' THEN
        RAISE EXCEPTION 'Base o rol inesperado; no continuar';
    END IF;
    IF current_setting('session_replication_role') <> 'origin' THEN
        RAISE EXCEPTION 'Modo de replicación inesperado; las restricciones deben estar activas';
    END IF;
    IF current_setting('server_version_num')::integer < 140000 THEN
        RAISE EXCEPTION 'Se requiere PostgreSQL 14 o superior';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') OR
       NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        RAISE EXCEPTION 'No se detectan los roles Supabase previstos';
    END IF;
    IF (SELECT count(*) FROM auth.users) <> 0 OR
       (SELECT count(*) FROM storage.objects) <> 0 THEN
        RAISE EXCEPTION 'El proyecto contiene usuarios/archivos: detenerse sin borrarlos';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'f')
    ) THEN
        RAISE EXCEPTION 'Hay tablas en public: revisar aislamiento';
    END IF;
`
}

export function markerGuard(sourceDigest) {
  return `
    SELECT obj_description(n.oid, 'pg_namespace')::jsonb INTO v_marker
    FROM pg_namespace n
    WHERE n.nspname = 'aquasmart' AND n.nspowner = (SELECT oid FROM pg_roles WHERE rolname = current_user);
    IF v_marker IS NULL OR
       v_marker->>'purpose' IS DISTINCT FROM 'aquasmart-validation-only' OR
       v_marker->>'project_ref' IS DISTINCT FROM expected_project_ref OR
       v_marker->>'validation_id' IS DISTINCT FROM expected_validation_id OR
       v_marker->>'source_digest' IS DISTINCT FROM ${literal(sourceDigest)} THEN
        RAISE EXCEPTION 'Marca, propietario o versión de fuentes incorrectos';
    END IF;
`
}

export function structureGuard(triggerNames) {
  return `
    IF (SELECT array_agg(c.relname::text ORDER BY c.relname)
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'aquasmart' AND c.relkind IN ('r', 'p', 'f', 'v', 'm'))
       IS DISTINCT FROM
       (SELECT array_agg(t ORDER BY t) FROM unnest(${textArray(TABLES)}) t) THEN
        RAISE EXCEPTION 'Las relaciones no coinciden con las ocho tablas esperadas';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'aquasmart' AND c.relkind = 'r'
          AND (NOT c.relrowsecurity OR c.relowner <> (SELECT oid FROM pg_roles WHERE rolname = current_user))
    ) THEN
        RAISE EXCEPTION 'RLS deshabilitado o propietario inesperado';
    END IF;
    IF (SELECT array_agg(t.tgname::text ORDER BY t.tgname)
        FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'aquasmart' AND NOT t.tgisinternal AND t.tgenabled IN ('O', 'A'))
       IS DISTINCT FROM
       (SELECT array_agg(t ORDER BY t) FROM unnest(${textArray(triggerNames)}) t) THEN
        RAISE EXCEPTION 'Faltan triggers o hay triggers no previstos';
    END IF;
    IF (SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'aquasmart') <> 8 OR EXISTS (
        SELECT 1 FROM pg_constraint k JOIN pg_namespace n ON n.oid = k.connamespace
        WHERE n.nspname = 'aquasmart' AND NOT k.convalidated
    ) THEN
        RAISE EXCEPTION 'Inventario de funciones o validación de restricciones inesperados';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'aquasmart') THEN
        RAISE EXCEPTION 'Hay políticas no previstas en el esquema de validación';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'aquasmart' AND p.prosecdef
    ) THEN
        RAISE EXCEPTION 'No se permiten funciones SECURITY DEFINER';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_roles r WHERE r.rolname IN ('anon', 'authenticated')
        AND (has_schema_privilege(r.oid, 'aquasmart', 'USAGE') OR
             has_schema_privilege(r.oid, 'aquasmart', 'CREATE'))
    ) OR EXISTS (
        SELECT 1 FROM pg_roles r CROSS JOIN pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE r.rolname IN ('anon', 'authenticated') AND n.nspname = 'aquasmart' AND c.relkind = 'r'
          AND (has_table_privilege(r.oid, c.oid, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') OR
               has_any_column_privilege(r.oid, c.oid, 'SELECT,INSERT,UPDATE,REFERENCES'))
    ) OR EXISTS (
        SELECT 1 FROM pg_roles r CROSS JOIN pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE r.rolname IN ('anon', 'authenticated') AND n.nspname = 'aquasmart'
          AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'Hay permisos API no previstos: no omitir esta guarda';
    END IF;
`
}

export function emptyGuard() {
  return `
    FOREACH v_table IN ARRAY ${textArray(TABLES)} LOOP
        EXECUTE format('SELECT count(*) FROM aquasmart.%I', v_table) INTO v_rows;
        IF v_rows <> 0 THEN
            RAISE EXCEPTION 'Tabla % con datos: no validar ni limpiar automáticamente', v_table;
        END IF;
    END LOOP;
`
}

export function lockTables() {
  return 'LOCK TABLE ' + TABLES.map(t => 'aquasmart.' + t).join(', ') + ' IN ACCESS EXCLUSIVE MODE;\n'
}

export function countsQuery() {
  return TABLES.map((table, i) =>
    "SELECT '" + table + "' AS entity, count(*) AS actual_rows, " + COUNTS[i] +
    ' AS expected_demo_rows FROM aquasmart.' + table).join('\nUNION ALL\n') + ';\n'
}

export function revokeApiAccess() {
  return `
REVOKE ALL ON SCHEMA aquasmart FROM anon, authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA aquasmart FROM anon, authenticated;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA aquasmart FROM anon, authenticated;
`
}
