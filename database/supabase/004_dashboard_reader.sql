-- Fase 03.1: revisión local únicamente. NO ejecutar sin autorización específica.
-- En la copia de SQL Editor, tras comprobar el proyecto en la URL:
-- cambiar confirmed_project_ref y confirmed_readonly_setup; conservar las demás guardas.
-- Crea un rol SIN LOGIN ni contraseña. La activación de credenciales es un paso separado.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '15s';

DO $guard$
DECLARE
    confirmed_project_ref text := 'RETYPE_PROJECT_REF_HERE';
    confirmed_readonly_setup boolean := false;
    marker jsonb;
    table_name text;
    expected_counts integer[] := ARRAY[1,3,3,9,48,3,6,3];
    observed_count bigint;
    position integer := 0;
BEGIN
    IF NOT confirmed_readonly_setup OR confirmed_project_ref <> 'edetpdjblacfooheyvsa' THEN
        RAISE EXCEPTION 'Operación bloqueada: autorizar y confirmar proyecto en el panel';
    END IF;
    IF current_user <> 'postgres' OR current_database() <> 'postgres'
       OR current_setting('session_replication_role') <> 'origin' THEN
        RAISE EXCEPTION 'Destino, rol o replicación inesperados';
    END IF;
    SELECT obj_description(oid, 'pg_namespace')::jsonb INTO marker
    FROM pg_namespace WHERE nspname = 'aquasmart'
    AND nspowner = (SELECT oid FROM pg_roles WHERE rolname = current_user);
    IF marker IS NULL
       OR marker->>'purpose' IS DISTINCT FROM 'aquasmart-validation-only'
       OR marker->>'project_ref' IS DISTINCT FROM 'edetpdjblacfooheyvsa'
       OR marker->>'validation_id' IS DISTINCT FROM '5f6aeee4-ec86-48d7-9dae-565a7adcbc2c'
       OR marker->>'source_digest' IS DISTINCT FROM '135f24b9d0e60ad440ba20345a5cf8e5a1814565edfe2feeaff264dd53a76ebc'
       OR marker->>'validated_checks' IS DISTINCT FROM '69'
       OR marker->>'last_run_id' IS DISTINCT FROM 'ad03de0d-464d-42f4-9b76-37d28e9ffc1b' THEN
        RAISE EXCEPTION 'Evidencia o marcador no coincide con el cierre validado';
    END IF;
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'aquasmart_dashboard_reader')
       OR EXISTS (SELECT FROM pg_policies WHERE schemaname = 'aquasmart') THEN
        RAISE EXCEPTION 'Rol o políticas ya existen: revisar, no sobrescribir';
    END IF;
    IF (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'aquasmart' AND c.relkind IN ('r','p')) <> 8 THEN
        RAISE EXCEPTION 'Inventario de tablas inesperado';
    END IF;
    FOREACH table_name IN ARRAY ARRAY['residentials','sectors','tanks','sensors',
                                      'sensor_readings','incidents','incident_events','alerts'] LOOP
        position := position + 1;
        IF NOT EXISTS (SELECT FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                       WHERE n.nspname = 'aquasmart' AND c.relname = table_name AND c.relrowsecurity) THEN
            RAISE EXCEPTION 'Falta tabla o RLS: %', table_name;
        END IF;
        EXECUTE format('LOCK TABLE aquasmart.%I IN SHARE MODE', table_name);
        EXECUTE format('SELECT count(*) FROM aquasmart.%I', table_name) INTO observed_count;
        IF observed_count <> expected_counts[position] THEN
            RAISE EXCEPTION 'Conteo inesperado en %', table_name;
        END IF;
    END LOOP;
END;
$guard$;

CREATE ROLE aquasmart_dashboard_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5;
ALTER ROLE aquasmart_dashboard_reader SET default_transaction_read_only = on;
ALTER ROLE aquasmart_dashboard_reader SET statement_timeout = '5s';
ALTER ROLE aquasmart_dashboard_reader SET lock_timeout = '2s';
ALTER ROLE aquasmart_dashboard_reader SET idle_in_transaction_session_timeout = '15s';
ALTER ROLE aquasmart_dashboard_reader SET search_path = pg_catalog;
GRANT CONNECT ON DATABASE postgres TO aquasmart_dashboard_reader;
GRANT USAGE ON SCHEMA aquasmart TO aquasmart_dashboard_reader;

GRANT SELECT (id, name, latitude, longitude) ON aquasmart.residentials TO aquasmart_dashboard_reader;
GRANT SELECT (id, residential_id, name, latitude, longitude) ON aquasmart.sectors TO aquasmart_dashboard_reader;
GRANT SELECT (id, sector_id, name, capacity_m3, latitude, longitude, ar_marker_code)
    ON aquasmart.tanks TO aquasmart_dashboard_reader;
GRANT SELECT (id, tank_id, name, measurement_kind, flow_role, status, latitude, longitude)
    ON aquasmart.sensors TO aquasmart_dashboard_reader;
GRANT SELECT (id, sensor_id, value, measured_at, received_at, source)
    ON aquasmart.sensor_readings TO aquasmart_dashboard_reader;
GRANT SELECT (id, sector_id, tank_id, description, status, latitude, longitude, created_at, updated_at, source)
    ON aquasmart.incidents TO aquasmart_dashboard_reader;
GRANT SELECT (id, sensor_id, reading_id, rule_code, severity, message, opened_at, closed_at, source)
    ON aquasmart.alerts TO aquasmart_dashboard_reader;

CREATE POLICY dashboard_read ON aquasmart.residentials FOR SELECT TO aquasmart_dashboard_reader
    USING (id = '10000000-0000-4000-8000-000000000001'::uuid);
CREATE POLICY dashboard_read ON aquasmart.sectors FOR SELECT TO aquasmart_dashboard_reader
    USING (residential_id = '10000000-0000-4000-8000-000000000001'::uuid);
CREATE POLICY dashboard_read ON aquasmart.tanks FOR SELECT TO aquasmart_dashboard_reader
    USING (EXISTS (SELECT 1 FROM aquasmart.sectors s WHERE s.id = sector_id));
CREATE POLICY dashboard_read ON aquasmart.sensors FOR SELECT TO aquasmart_dashboard_reader
    USING (EXISTS (SELECT 1 FROM aquasmart.tanks t WHERE t.id = tank_id));
CREATE POLICY dashboard_read ON aquasmart.sensor_readings FOR SELECT TO aquasmart_dashboard_reader
    USING (source = 'simulated' AND EXISTS (SELECT 1 FROM aquasmart.sensors s WHERE s.id = sensor_id));
CREATE POLICY dashboard_read ON aquasmart.incidents FOR SELECT TO aquasmart_dashboard_reader
    USING (source = 'demo_seed' AND EXISTS (SELECT 1 FROM aquasmart.sectors s WHERE s.id = sector_id));
CREATE POLICY dashboard_read ON aquasmart.alerts FOR SELECT TO aquasmart_dashboard_reader
    USING (source = 'simulated' AND EXISTS (SELECT 1 FROM aquasmart.sensors s WHERE s.id = sensor_id));

DO $verify$
DECLARE
    table_name text;
    column_name text;
    role_id oid := (SELECT oid FROM pg_roles WHERE rolname = 'aquasmart_dashboard_reader');
BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE oid = role_id
               AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls OR rolcanlogin))
       OR EXISTS (SELECT FROM pg_auth_members WHERE member = role_id)
       OR has_schema_privilege('aquasmart_dashboard_reader', 'aquasmart', 'CREATE') THEN
        RAISE EXCEPTION 'Privilegios de rol inesperados';
    END IF;
    FOR table_name IN SELECT tablename FROM pg_tables WHERE schemaname = 'aquasmart' LOOP
        IF has_table_privilege('aquasmart_dashboard_reader', 'aquasmart.' || table_name, 'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
           OR has_any_column_privilege('aquasmart_dashboard_reader', 'aquasmart.' || table_name, 'INSERT,UPDATE,REFERENCES') THEN
            RAISE EXCEPTION 'Privilegios de escritura inesperados';
        END IF;
        IF has_schema_privilege('anon', 'aquasmart', 'USAGE,CREATE')
           OR has_schema_privilege('authenticated', 'aquasmart', 'USAGE,CREATE')
           OR has_any_column_privilege('anon', 'aquasmart.' || table_name, 'SELECT,INSERT,UPDATE,REFERENCES')
           OR has_any_column_privilege('authenticated', 'aquasmart.' || table_name, 'SELECT,INSERT,UPDATE,REFERENCES') THEN
            RAISE EXCEPTION 'Acceso API inesperado';
        END IF;
    END LOOP;
    IF has_any_column_privilege('aquasmart_dashboard_reader', 'aquasmart.incident_events', 'SELECT') THEN
        RAISE EXCEPTION 'No permitir acceso al historial privado';
    END IF;
    FOREACH column_name IN ARRAY ARRAY['reporter_id','photo_object_path','photo_mime_type','photo_size_bytes'] LOOP
        IF has_column_privilege('aquasmart_dashboard_reader', 'aquasmart.incidents', column_name, 'SELECT') THEN
            RAISE EXCEPTION 'No permitir columnas privadas';
        END IF;
    END LOOP;
    IF EXISTS (
        SELECT FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'aquasmart'
        AND has_function_privilege('aquasmart_dashboard_reader', p.oid, 'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'No permitir ejecución de funciones de dominio';
    END IF;
    IF (SELECT count(*) FROM pg_policies WHERE schemaname = 'aquasmart'
        AND roles = ARRAY['aquasmart_dashboard_reader']::name[] AND cmd = 'SELECT') <> 7 THEN
        RAISE EXCEPTION 'Inventario de políticas inesperado';
    END IF;
END;
$verify$;

COMMIT;
SELECT 'READONLY_ROLE_PREPARED_NOLOGIN' AS result;
