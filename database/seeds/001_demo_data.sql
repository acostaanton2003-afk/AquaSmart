-- Datos sintéticos fijos. No crea cuentas Auth, archivos ni simulación en tiempo real.
-- El ejecutor de pruebas puede incluirlo dentro de su transacción.
INSERT INTO aquasmart.residentials (id, name, latitude, longitude, created_at)
VALUES ('10000000-0000-4000-8000-000000000001', 'Residencial Demo Aqua', 15.500000, -88.030000, '2026-12-10T17:59:00Z')
ON CONFLICT (id) DO NOTHING;

INSERT INTO aquasmart.sectors (id, residential_id, name, latitude, longitude, created_at)
SELECT ('20000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       '10000000-0000-4000-8000-000000000001'::uuid,
       'Sector Demo ' || n, 15.500000 + n * 0.001, -88.030000 - n * 0.001, '2026-12-10T17:59:00Z'::timestamptz
FROM generate_series(1, 3) AS n
ON CONFLICT (id) DO NOTHING;

INSERT INTO aquasmart.tanks (id, sector_id, name, capacity_m3, latitude, longitude, ar_marker_code, created_at)
SELECT ('30000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       ('20000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       'Tanque Demo ' || n, 50.000, 15.500200 + n * 0.001, -88.030200 - n * 0.001,
       'tank-demo-0' || n, '2026-12-10T17:59:00Z'::timestamptz
FROM generate_series(1, 3) AS n
ON CONFLICT (id) DO NOTHING;

INSERT INTO aquasmart.sensors
    (id, tank_id, name, measurement_kind, flow_role, status, enabled_at, latitude, longitude, created_at)
SELECT ('40000000-0000-4000-8000-' || lpad((n * 10 + k)::text, 12, '0'))::uuid,
       ('30000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       CASE k WHEN 1 THEN 'Nivel' WHEN 2 THEN 'Caudal de entrada' ELSE 'Caudal de salida' END,
       CASE k WHEN 1 THEN 'level' ELSE 'flow' END,
       CASE k WHEN 2 THEN 'inlet' WHEN 3 THEN 'outlet' ELSE NULL END,
       'enabled', '2026-12-10T17:59:00Z'::timestamptz,
       15.500200 + n * 0.001 + k * 0.000010, -88.030200 - n * 0.001 - k * 0.000010,
       '2026-12-10T17:59:00Z'::timestamptz
FROM generate_series(1, 3) AS n CROSS JOIN generate_series(1, 3) AS k
ON CONFLICT (id) DO NOTHING;

-- Seis muestras fijas por sensor, excepto el 33 sin recepción (desconexión ilustrativa).
INSERT INTO aquasmart.sensor_readings (id, sensor_id, value, measured_at, received_at, source, created_at)
SELECT ('50000000-0000-4000-8000-' || lpad(((n * 10 + k) * 100 + sample)::text, 12, '0'))::uuid,
       ('40000000-0000-4000-8000-' || lpad((n * 10 + k)::text, 12, '0'))::uuid,
       CASE
           WHEN n = 1 AND k = 1 THEN (ARRAY[50,35,18,17,16,15])[sample + 1]
           WHEN n = 2 AND k = 3 THEN (ARRAY[8,10,18,20,22,24])[sample + 1]
           WHEN k = 1 THEN 70 - sample
           ELSE 8 + sample
       END,
       '2026-12-10T18:00:00Z'::timestamptz + sample * interval '5 seconds',
       '2026-12-10T18:00:01Z'::timestamptz + sample * interval '5 seconds',
       'simulated', '2026-12-10T18:00:01Z'::timestamptz + sample * interval '5 seconds'
FROM generate_series(1, 3) AS n CROSS JOIN generate_series(1, 3) AS k
CROSS JOIN generate_series(0, 5) AS sample
WHERE NOT (n = 3 AND k = 3)
ON CONFLICT (id) DO NOTHING;

-- Los triggers crean un evento inicial automáticamente.
INSERT INTO aquasmart.incidents
    (id, sector_id, tank_id, reporter_id, source, description, latitude, longitude, created_at, updated_at)
SELECT ('60000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       ('20000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       ('30000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       NULL, 'demo_seed', 'Observación sintética de prueba en tanque ' || n,
       15.500200 + n * 0.001, -88.030200 - n * 0.001,
       '2026-12-10T18:01:00Z'::timestamptz, '2026-12-10T18:01:00Z'::timestamptz
FROM generate_series(1, 3) AS n
ON CONFLICT (id) DO NOTHING;

-- WHERE NOT EXISTS evita disparar validadores de secuencia al repetir las semillas.
INSERT INTO aquasmart.incident_events
    (id, incident_id, actor_id, sequence_number, from_status, to_status, created_at)
SELECT ('80000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       ('60000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid,
       NULL, 2, 'open', 'in_progress', '2026-12-10T18:02:00Z'::timestamptz
FROM generate_series(2, 3) AS n
WHERE NOT EXISTS (
    SELECT 1 FROM aquasmart.incident_events
    WHERE id = ('80000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid
);

INSERT INTO aquasmart.incident_events
    (id, incident_id, actor_id, sequence_number, from_status, to_status, created_at)
SELECT '80000000-0000-4000-8000-000000000004'::uuid,
       '60000000-0000-4000-8000-000000000003'::uuid, NULL, 3, 'in_progress', 'resolved',
       '2026-12-10T18:03:00Z'::timestamptz
WHERE NOT EXISTS (
    SELECT 1 FROM aquasmart.incident_events WHERE id = '80000000-0000-4000-8000-000000000004'
);

INSERT INTO aquasmart.alerts
    (id, sensor_id, reading_id, rule_code, severity, message, evidence, opened_at, created_at)
VALUES
('70000000-0000-4000-8000-000000000001', '40000000-0000-4000-8000-000000000011',
 '50000000-0000-4000-8000-000000001105', 'low_level', 'critical',
 'Nivel simulado inferior a 20%.',
 '{"rule_version":1,"observed_percent":15,"threshold_percent":20,"recovery_percent":25}',
 '2026-12-10T18:00:27Z', '2026-12-10T18:00:27Z'),
('70000000-0000-4000-8000-000000000002', '40000000-0000-4000-8000-000000000023',
 '50000000-0000-4000-8000-000000002305', 'possible_leak', 'warning',
 'Posible fuga simulada: requiere verificación humana.',
 '{"rule_version":1,"scenario":"low_demand","threshold_lpm":15,"values_lpm":[20,22,24],"window_start":"2026-12-10T18:00:15Z","window_end":"2026-12-10T18:00:25Z"}',
 '2026-12-10T18:00:27Z', '2026-12-10T18:00:27Z'),
('70000000-0000-4000-8000-000000000003', '40000000-0000-4000-8000-000000000033',
 NULL, 'sensor_offline', 'warning',
 'Sensor simulado sin recepción durante más de 30 segundos.',
 '{"rule_version":1,"last_received_at":null,"enabled_at":"2026-12-10T17:59:00Z","timeout_seconds":30,"evaluated_at":"2026-12-10T18:00:27Z"}',
 '2026-12-10T18:00:27Z', '2026-12-10T18:00:27Z')
ON CONFLICT (id) DO NOTHING;
