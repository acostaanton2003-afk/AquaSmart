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
SELECT pg_temp.assert_true((SELECT count(*) = 1 FROM aquasmart.residentials), 'Registros válidos: residentials');
SELECT pg_temp.assert_true((SELECT count(*) = 3 FROM aquasmart.sectors), 'Registros válidos: sectors');
SELECT pg_temp.assert_true((SELECT count(*) = 3 FROM aquasmart.tanks), 'Registros válidos: tanks');
SELECT pg_temp.assert_true((SELECT count(*) = 9 FROM aquasmart.sensors), 'Registros válidos: sensors');
SELECT pg_temp.assert_true((SELECT count(*) = 48 FROM aquasmart.sensor_readings), 'Registros válidos: sensor_readings');
SELECT pg_temp.assert_true((SELECT count(*) = 3 FROM aquasmart.incidents), 'Registros válidos: incidents');
SELECT pg_temp.assert_true((SELECT count(*) = 6 FROM aquasmart.incident_events), 'Registros válidos: incident_events');
SELECT pg_temp.assert_true((SELECT count(*) = 3 FROM aquasmart.alerts), 'Registros válidos: alerts');
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sectors (residential_id,name,latitude,longitude) VALUES ('ffffffff-ffff-4fff-8fff-ffffffffffff','Inválido',15,-88)
    $test$,
    '23503', 'FK inexistente'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('ffffffff-ffff-4fff-8fff-ffffffffffff',1,'2026-12-11T00:00:00Z')
    $test$,
    '23503', 'Sensor inexistente'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET capacity_m3 = -1 WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Capacidad negativa'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET capacity_m3 = 0 WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Capacidad cero'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET capacity_m3 = 'NaN' WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Capacidad NaN'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('40000000-0000-4000-8000-000000000011',101,'2026-12-11T00:00:00Z')
    $test$,
    '23514', 'Porcentaje mayor a cien'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('40000000-0000-4000-8000-000000000011',-1,'2026-12-11T00:00:00Z')
    $test$,
    '23514', 'Porcentaje negativo'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('40000000-0000-4000-8000-000000000023',-1,'2026-12-11T00:00:00Z')
    $test$,
    '23514', 'Caudal negativo'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('40000000-0000-4000-8000-000000000023','NaN','2026-12-11T00:00:00Z')
    $test$,
    '23514', 'Valor NaN'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET latitude = 91 WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Latitud inválida'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET longitude = -181 WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Longitud inválida'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET latitude = 'NaN' WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Coordenada NaN'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET ar_marker_code = 'tank-demo-01' WHERE id = '30000000-0000-4000-8000-000000000002'
    $test$,
    '23505', 'Marcador duplicado'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET ar_marker_code = 'TANQUE PRIVADO' WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Marcador con caracteres inválidos'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.sensors SET status = 'online' WHERE id = '40000000-0000-4000-8000-000000000011'
    $test$,
    '23514', 'Estado de sensor inválido'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.sensors SET status = 'disabled' WHERE id = '40000000-0000-4000-8000-000000000011'
    $test$,
    '23514', 'Habilitación incoherente'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensors (tank_id,name,measurement_kind,latitude,longitude) VALUES ('30000000-0000-4000-8000-000000000001','Sin rol','flow',15,-88)
    $test$,
    '23514', 'Rol de caudal ausente'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.incidents SET status = 'closed' WHERE id = '60000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Estado de incidencia inválido'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.alerts SET severity = 'emergency' WHERE id = '70000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Severidad inválida'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.incidents (sector_id,tank_id,source,description,latitude,longitude) VALUES ('20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002','demo_seed','Reporte sintético de prueba',15,-88)
    $test$,
    '23503', 'Incidencia con tanque de otro sector'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.alerts (sensor_id,reading_id,rule_code,severity,message,evidence) VALUES ('40000000-0000-4000-8000-000000000021','50000000-0000-4000-8000-000000001105','low_level','critical','Nivel simulado','{"rule_version":1}')
    $test$,
    '23503', 'Alerta con lectura de otro sensor'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.alerts (sensor_id,reading_id,rule_code,message,evidence) VALUES ('40000000-0000-4000-8000-000000000012','50000000-0000-4000-8000-000000001105','possible_leak','Posible fuga simulada','{"rule_version":1}')
    $test$,
    '23514', 'Regla incompatible con entrada'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.incidents (sector_id,description,latitude,longitude) VALUES ('20000000-0000-4000-8000-000000000001','Reporte sin usuario autenticado',15,-88)
    $test$,
    '23514', 'Reporte humano sin identidad'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.incidents (sector_id,source,description,latitude,longitude,status) VALUES ('20000000-0000-4000-8000-000000000001','demo_seed','Reporte sintético de prueba',15,-88,'resolved')
    $test$,
    '23514', 'No crear incidencia resuelta'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.incidents SET status = 'in_progress' WHERE id = '60000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'No cambiar estado sin evento'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.incident_events (incident_id,sequence_number,from_status,to_status) VALUES ('60000000-0000-4000-8000-000000000001',2,'open','resolved')
    $test$,
    '23514', 'No saltar estados'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.incident_events (incident_id,sequence_number,from_status,to_status) VALUES ('60000000-0000-4000-8000-000000000001',3,'open','in_progress')
    $test$,
    '23514', 'No saltar secuencias'
);
SELECT pg_temp.expect_failure(
    $test$
    DELETE FROM aquasmart.incident_events WHERE incident_id = '60000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'No borrar eventos'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.incident_events SET to_status = 'resolved' WHERE incident_id = '60000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'No modificar eventos'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.sensor_readings SET value = 19 WHERE id = '50000000-0000-4000-8000-000000001105'
    $test$,
    '23514', 'No modificar lecturas'
);
SELECT pg_temp.expect_failure(
    $test$
    DELETE FROM aquasmart.sensor_readings WHERE id = '50000000-0000-4000-8000-000000001105'
    $test$,
    '23514', 'No borrar lecturas'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.sensors SET tank_id = '30000000-0000-4000-8000-000000000002' WHERE id = '40000000-0000-4000-8000-000000000011'
    $test$,
    '23514', 'No reasignar sensor'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.sensors SET measurement_kind = 'flow', flow_role = 'outlet' WHERE id = '40000000-0000-4000-8000-000000000011'
    $test$,
    '23514', 'No cambiar tipo de medición'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET sector_id = '20000000-0000-4000-8000-000000000002' WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'No mover tanque'
);
SELECT pg_temp.expect_failure(
    $test$
    DELETE FROM aquasmart.residentials WHERE id = '10000000-0000-4000-8000-000000000001'
    $test$,
    '23503', 'No borrar residencial con sectores'
);
SELECT pg_temp.expect_failure(
    $test$
    DELETE FROM aquasmart.tanks WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23503', 'No borrar tanque con sensores'
);
SELECT pg_temp.expect_failure(
    $test$
    DELETE FROM aquasmart.sensors WHERE id = '40000000-0000-4000-8000-000000000011'
    $test$,
    '23503', 'No borrar sensor con lecturas'
);
SELECT pg_temp.expect_failure(
    $test$
    DELETE FROM aquasmart.incidents WHERE id = '60000000-0000-4000-8000-000000000001'
    $test$,
    '23503', 'No borrar incidencia con historia'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('40000000-0000-4000-8000-000000000011',15,'2026-12-10T18:00:25Z')
    $test$,
    '23505', 'Muestra duplicada'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.alerts (sensor_id,reading_id,rule_code,severity,message,evidence) VALUES ('40000000-0000-4000-8000-000000000011','50000000-0000-4000-8000-000000001105','low_level','critical','Nivel simulado','{"rule_version":1}')
    $test$,
    '23505', 'Alerta activa duplicada'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.incidents SET photo_size_bytes = 100 WHERE id = '60000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Foto parcial'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.alerts SET closed_at = '2026-12-10T17:00:00Z' WHERE id = '70000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Cierre anterior a apertura'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.alerts SET evidence = '{}' WHERE id = '70000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Evidencia sin versión'
);
SELECT pg_temp.expect_failure(
    $test$
    INSERT INTO aquasmart.sensor_readings (sensor_id,value,measured_at) VALUES ('40000000-0000-4000-8000-000000000011',10,'infinity')
    $test$,
    '23514', 'Fecha infinita'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET name = NULL WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23502', 'Nombre obligatorio'
);
SELECT pg_temp.expect_failure(
    $test$
    UPDATE aquasmart.tanks SET id = gen_random_uuid() WHERE id = '30000000-0000-4000-8000-000000000001'
    $test$,
    '23514', 'Clave primaria inmutable'
);

-- Transición válida: el INSERT del evento actualiza el estado de forma atómica.
INSERT INTO aquasmart.incident_events (incident_id, sequence_number, from_status, to_status, created_at)
VALUES ('60000000-0000-4000-8000-000000000001', 2, 'open', 'in_progress', '2026-12-10T18:02:00Z');
SELECT pg_temp.assert_true(
    (SELECT status = 'in_progress' FROM aquasmart.incidents WHERE id = '60000000-0000-4000-8000-000000000001'),
    'Evento sincroniza el estado');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 2 FROM aquasmart.incident_events WHERE incident_id = '60000000-0000-4000-8000-000000000001'),
    'Evento conserva historia previa');

UPDATE aquasmart.incidents
SET photo_object_path = 'incidents/60000000-0000-4000-8000-000000000001/a0000000-0000-4000-8000-000000000001.jpg',
    photo_mime_type = 'image/jpeg', photo_size_bytes = 100
WHERE id = '60000000-0000-4000-8000-000000000001';
SELECT pg_temp.assert_true(
    (SELECT photo_size_bytes = 100 FROM aquasmart.incidents WHERE id = '60000000-0000-4000-8000-000000000001'),
    'Metadatos válidos de foto; no representa archivo cargado');
SELECT pg_temp.assert_true(
    (SELECT count(*) = 8 AND bool_and(relrowsecurity)
     FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = 'aquasmart' AND c.relkind = 'r'),
    'RLS habilitado en ocho tablas');
SELECT pg_temp.assert_true(
    NOT EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                WHERE n.nspname = 'aquasmart' AND p.prosecdef),
    'Sin funciones SECURITY DEFINER');

SELECT count(*) AS passed_checks FROM pg_temp.test_results;
ROLLBACK;
-- Los fixtures, cambios y auxiliares de esta prueba no quedan persistidos.
