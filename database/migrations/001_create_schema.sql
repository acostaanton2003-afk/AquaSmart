-- 001: estructura PostgreSQL 14+; sin dependencia de Auth ni extensiones.
-- Aplicar una sola vez, como propietario, en una base aislada autorizada.
BEGIN;
CREATE SCHEMA aquasmart;
REVOKE ALL ON SCHEMA aquasmart FROM PUBLIC;

CREATE TABLE aquasmart.residentials (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    name text NOT NULL CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 100 AND name !~ '[[:cntrl:]]') UNIQUE,
    latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180)
);

CREATE TABLE aquasmart.sectors (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    residential_id uuid NOT NULL REFERENCES aquasmart.residentials(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    name text NOT NULL CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 80 AND name !~ '[[:cntrl:]]'),
    latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    UNIQUE (residential_id, name)
);

CREATE TABLE aquasmart.tanks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    sector_id uuid NOT NULL REFERENCES aquasmart.sectors(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    name text NOT NULL CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 80 AND name !~ '[[:cntrl:]]'),
    capacity_m3 numeric(10,3) NOT NULL CHECK (capacity_m3 > 0 AND capacity_m3 < 'Infinity'::numeric),
    latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    ar_marker_code text UNIQUE CHECK (
        char_length(ar_marker_code) BETWEEN 1 AND 64 AND ar_marker_code ~ '^[a-z0-9-]+$'
    ),
    UNIQUE (sector_id, name),
    -- Clave de referencia compuesta: evita una incidencia con tanque de otro sector.
    UNIQUE (id, sector_id)
);

CREATE TABLE aquasmart.sensors (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    tank_id uuid NOT NULL REFERENCES aquasmart.tanks(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    name text NOT NULL CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 80 AND name !~ '[[:cntrl:]]'),
    measurement_kind text NOT NULL CHECK (measurement_kind IN ('level', 'flow')),
    flow_role text,
    status text NOT NULL DEFAULT 'enabled' CHECK (status IN ('enabled', 'disabled')),
    enabled_at timestamptz DEFAULT now() CHECK (enabled_at IS NULL OR isfinite(enabled_at)),
    latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    CHECK (
        (measurement_kind = 'level' AND flow_role IS NULL) OR
        (measurement_kind = 'flow' AND flow_role IS NOT NULL AND flow_role IN ('inlet', 'outlet'))
    ),
    CHECK ((status = 'enabled' AND enabled_at IS NOT NULL) OR
           (status = 'disabled' AND enabled_at IS NULL)),
    UNIQUE (tank_id, name),
    UNIQUE (tank_id, flow_role)
);

CREATE TABLE aquasmart.sensor_readings (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    sensor_id uuid NOT NULL REFERENCES aquasmart.sensors(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    value numeric(12,3) NOT NULL CHECK (value >= 0 AND value < 'Infinity'::numeric),
    measured_at timestamptz NOT NULL CHECK (isfinite(measured_at)),
    received_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(received_at)),
    source text NOT NULL DEFAULT 'simulated' CHECK (source = 'simulated'),
    UNIQUE (sensor_id, measured_at),
    -- Necesario para que alerts pueda referenciar la pareja lectura/sensor.
    UNIQUE (id, sensor_id)
);
CREATE INDEX sensor_readings_receipt_idx ON aquasmart.sensor_readings(sensor_id, received_at);

CREATE TABLE aquasmart.incidents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    sector_id uuid NOT NULL REFERENCES aquasmart.sectors(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    tank_id uuid,
    -- FK a Auth se agrega por separado, nunca se crean usuarios semilla.
    reporter_id uuid,
    source text NOT NULL DEFAULT 'user_report' CHECK (source IN ('user_report', 'demo_seed')),
    description text NOT NULL CHECK (
        description = btrim(description) AND char_length(description) BETWEEN 10 AND 1000
        AND description !~ '[[:cntrl:]]'
    ),
    latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    status text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved')),
    photo_object_path text UNIQUE,
    photo_mime_type text,
    photo_size_bytes integer,
    updated_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(updated_at) AND updated_at >= created_at),
    FOREIGN KEY (tank_id, sector_id) REFERENCES aquasmart.tanks(id, sector_id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CHECK (
        (photo_object_path IS NULL AND photo_mime_type IS NULL AND photo_size_bytes IS NULL) OR
        (photo_object_path IS NOT NULL AND photo_mime_type IS NOT NULL AND photo_size_bytes IS NOT NULL
         AND photo_mime_type IN ('image/jpeg', 'image/png')
         AND photo_size_bytes BETWEEN 1 AND 5242880
         AND photo_object_path ~ (
             '^incidents/' || id::text || '/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(jpg|png)$'
         )
         AND ((photo_mime_type = 'image/jpeg' AND right(photo_object_path, 4) = '.jpg') OR
              (photo_mime_type = 'image/png' AND right(photo_object_path, 4) = '.png')))
    )
);
CREATE INDEX incidents_sector_status_idx ON aquasmart.incidents(sector_id, status, created_at);
CREATE INDEX incidents_reporter_idx ON aquasmart.incidents(reporter_id, created_at);
CREATE INDEX incidents_tank_idx ON aquasmart.incidents(tank_id);

CREATE TABLE aquasmart.incident_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    incident_id uuid NOT NULL REFERENCES aquasmart.incidents(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    actor_id uuid,
    sequence_number integer NOT NULL CHECK (sequence_number > 0),
    from_status text,
    to_status text NOT NULL CHECK (to_status IN ('open', 'in_progress', 'resolved')),
    CHECK (
        (sequence_number = 1 AND from_status IS NULL AND to_status = 'open') OR
        (sequence_number > 1 AND from_status IS NOT NULL AND (
            (from_status = 'open' AND to_status = 'in_progress') OR
            (from_status = 'in_progress' AND to_status = 'resolved')
        ))
    ),
    UNIQUE (incident_id, sequence_number)
);
CREATE INDEX incident_events_actor_idx ON aquasmart.incident_events(actor_id);

CREATE TABLE aquasmart.alerts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    sensor_id uuid NOT NULL REFERENCES aquasmart.sensors(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    reading_id uuid,
    rule_code text NOT NULL CHECK (rule_code IN ('low_level', 'possible_leak', 'sensor_offline')),
    severity text NOT NULL DEFAULT 'warning' CHECK (severity IN ('warning', 'critical')),
    message text NOT NULL CHECK (
        message = btrim(message) AND char_length(message) BETWEEN 1 AND 300
        AND message !~ '[[:cntrl:]]'
    ),
    evidence jsonb NOT NULL CHECK (
        jsonb_typeof(evidence) = 'object'
        AND octet_length(convert_to(evidence::text, 'UTF8')) <= 4096
        AND evidence ? 'rule_version'
        AND jsonb_typeof(evidence->'rule_version') = 'number'
    ),
    opened_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(opened_at)),
    closed_at timestamptz CHECK (closed_at IS NULL OR (isfinite(closed_at) AND closed_at >= opened_at)),
    source text NOT NULL DEFAULT 'simulated' CHECK (source = 'simulated'),
    FOREIGN KEY (reading_id, sensor_id) REFERENCES aquasmart.sensor_readings(id, sensor_id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CHECK (
        (rule_code = 'sensor_offline' AND reading_id IS NULL) OR
        (rule_code IN ('low_level', 'possible_leak') AND reading_id IS NOT NULL)
    ),
    CHECK ((rule_code = 'low_level' AND severity = 'critical') OR
           (rule_code IN ('possible_leak', 'sensor_offline') AND severity = 'warning'))
);
CREATE UNIQUE INDEX alerts_one_active_idx ON aquasmart.alerts(sensor_id, rule_code) WHERE closed_at IS NULL;
CREATE INDEX alerts_history_idx ON aquasmart.alerts(sensor_id, opened_at);
CREATE INDEX alerts_reading_idx ON aquasmart.alerts(reading_id);

-- Denegación inicial: sin políticas permisivas ni acceso de aplicación.
-- El propietario/superusuario puede administrar; RLS no lo aísla de sí mismo.
ALTER TABLE aquasmart.residentials ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.sectors ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.tanks ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.sensors ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.sensor_readings ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.incident_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE aquasmart.alerts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA aquasmart FROM PUBLIC;
COMMIT;
