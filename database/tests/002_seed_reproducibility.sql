\set ON_ERROR_STOP on
-- Requiere confirmación explícita y una base local AISLADA llamada aquasmart_test.
\if :{?aquasmart_test_authorized}
\else
    \echo 'Falta -v aquasmart_test_authorized=true. No se ejecutó la prueba.'
    \quit 3
\endif
\if :aquasmart_test_authorized
\else
    \quit 3
\endif
SELECT current_database() = 'aquasmart_test' AS correct_database \gset
\if :correct_database
\else
    \echo 'Solo se permite la base aislada aquasmart_test.'
    \quit 3
\endif

BEGIN;
SET LOCAL TIME ZONE 'UTC';
CREATE TEMP TABLE test_results (name text PRIMARY KEY);
CREATE FUNCTION pg_temp.assert_true(condition boolean, label text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    IF condition IS DISTINCT FROM true THEN
        RAISE EXCEPTION 'FALLO: %', label;
    END IF;
    INSERT INTO pg_temp.test_results VALUES (label);
    RAISE NOTICE 'OK: %', label;
END;
$$;
CREATE FUNCTION pg_temp.expect_failure(command text, expected_state text, label text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE actual_state text;
BEGIN
    BEGIN
        EXECUTE command;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS actual_state = RETURNED_SQLSTATE;
        IF actual_state <> expected_state THEN
            RAISE EXCEPTION 'FALLO %: se esperaba %, se obtuvo %', label, expected_state, actual_state;
        END IF;
        INSERT INTO pg_temp.test_results VALUES (label);
        RAISE NOTICE 'OK: %', label;
        RETURN;
    END;
    RAISE EXCEPTION 'FALLO %: se aceptó un registro inválido', label;
END;
$$;

SELECT pg_temp.assert_true(
    (SELECT count(*) = 0 FROM aquasmart.residentials), 'Base de pruebas vacía');
\ir ../seeds/001_demo_data.sql
SET CONSTRAINTS ALL IMMEDIATE;
CREATE TEMP TABLE fixture_snapshot (entity text PRIMARY KEY, row_count bigint, fingerprint text);
INSERT INTO pg_temp.fixture_snapshot SELECT 'residentials', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.residentials t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'sectors', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.sectors t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'tanks', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.tanks t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'sensors', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.sensors t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'sensor_readings', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.sensor_readings t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'incidents', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.incidents t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'incident_events', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.incident_events t;
INSERT INTO pg_temp.fixture_snapshot SELECT 'alerts', count(*),
    md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), ''))
    FROM aquasmart.alerts t;
\ir ../seeds/001_demo_data.sql
SELECT pg_temp.assert_true(
    (SELECT count(*) = 1 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'residentials')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'residentials')
     FROM aquasmart.residentials t),
    'Semilla sin duplicados ni cambios: residentials');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 3 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'sectors')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'sectors')
     FROM aquasmart.sectors t),
    'Semilla sin duplicados ni cambios: sectors');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 3 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'tanks')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'tanks')
     FROM aquasmart.tanks t),
    'Semilla sin duplicados ni cambios: tanks');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 9 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'sensors')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'sensors')
     FROM aquasmart.sensors t),
    'Semilla sin duplicados ni cambios: sensors');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 48 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'sensor_readings')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'sensor_readings')
     FROM aquasmart.sensor_readings t),
    'Semilla sin duplicados ni cambios: sensor_readings');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 3 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'incidents')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'incidents')
     FROM aquasmart.incidents t),
    'Semilla sin duplicados ni cambios: incidents');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 6 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'incident_events')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'incident_events')
     FROM aquasmart.incident_events t),
    'Semilla sin duplicados ni cambios: incident_events');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 3 AND count(*) = (SELECT row_count FROM pg_temp.fixture_snapshot WHERE entity = 'alerts')
     AND md5(coalesce(string_agg(to_jsonb(t)::text, E'\n' ORDER BY t.id), '')) =
         (SELECT fingerprint FROM pg_temp.fixture_snapshot WHERE entity = 'alerts')
     FROM aquasmart.alerts t),
    'Semilla sin duplicados ni cambios: alerts');
SELECT count(*) AS passed_checks FROM pg_temp.test_results;
ROLLBACK;
