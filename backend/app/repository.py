"""Explicit SELECTs scoped to the synthetic residential; values stay separate."""
from uuid import UUID

DEMO_RESIDENTIAL_ID = UUID("10000000-0000-4000-8000-000000000001")

RESIDENTIAL = """SELECT id, name, latitude, longitude FROM aquasmart.residentials WHERE id = %s"""
SECTORS = """SELECT id, residential_id, name, latitude, longitude FROM aquasmart.sectors
WHERE residential_id = %s ORDER BY id"""
TANKS = """SELECT t.id, t.sector_id, t.name, t.capacity_m3, t.latitude, t.longitude, t.ar_marker_code
FROM aquasmart.tanks t JOIN aquasmart.sectors s ON s.id = t.sector_id
WHERE s.residential_id = %s ORDER BY t.id"""
SENSORS = """SELECT x.id, x.tank_id, x.name, x.measurement_kind, x.flow_role, x.status,
x.latitude, x.longitude FROM aquasmart.sensors x
JOIN aquasmart.tanks t ON t.id = x.tank_id JOIN aquasmart.sectors s ON s.id = t.sector_id
WHERE s.residential_id = %s ORDER BY x.id"""
LATEST = """SELECT DISTINCT ON (r.sensor_id) r.id, r.sensor_id, r.value, r.measured_at, r.received_at, r.source
FROM aquasmart.sensor_readings r JOIN aquasmart.sensors x ON x.id = r.sensor_id
JOIN aquasmart.tanks t ON t.id = x.tank_id JOIN aquasmart.sectors s ON s.id = t.sector_id
WHERE s.residential_id = %s AND r.source = 'simulated'
ORDER BY r.sensor_id, r.measured_at DESC, r.id DESC"""
INCIDENTS = """SELECT i.id, i.sector_id, i.tank_id, i.description, i.status, i.latitude, i.longitude,
i.created_at, i.updated_at, i.source FROM aquasmart.incidents i
JOIN aquasmart.sectors s ON s.id = i.sector_id
WHERE s.residential_id = %s AND i.source = 'demo_seed' ORDER BY i.created_at DESC, i.id"""
ALERTS = """SELECT a.id, a.sensor_id, a.reading_id, a.rule_code, a.severity, a.message,
a.opened_at, a.closed_at, a.source FROM aquasmart.alerts a
JOIN aquasmart.sensors x ON x.id = a.sensor_id JOIN aquasmart.tanks t ON t.id = x.tank_id
JOIN aquasmart.sectors s ON s.id = t.sector_id
WHERE s.residential_id = %s AND a.source = 'simulated' ORDER BY a.opened_at DESC, a.id"""
HISTORY = """SELECT r.id, r.sensor_id, r.value, r.measured_at, r.received_at, r.source
FROM aquasmart.sensor_readings r JOIN aquasmart.sensors x ON x.id = r.sensor_id
JOIN aquasmart.tanks t ON t.id = x.tank_id JOIN aquasmart.sectors s ON s.id = t.sector_id
WHERE s.residential_id = %s AND r.sensor_id = %s AND r.source = 'simulated'
AND (%s::timestamptz IS NULL OR r.measured_at >= %s)
AND (%s::timestamptz IS NULL OR r.measured_at <= %s)
ORDER BY r.measured_at DESC, r.id DESC LIMIT %s OFFSET %s"""


class MonitoringRepository:
    def __init__(self, connection):
        self.connection = connection

    def _rows(self, query, parameters):
        return self.connection.execute(query, parameters).fetchall()

    def snapshot(self):
        queries = {"residentials": RESIDENTIAL, "sectors": SECTORS, "tanks": TANKS,
                   "sensors": SENSORS, "readings": LATEST, "incidents": INCIDENTS, "alerts": ALERTS}
        return {key: self._rows(query, (DEMO_RESIDENTIAL_ID,)) for key, query in queries.items()}

    def sensor(self, sensor_id):
        rows = self._rows(
            SENSORS.replace("ORDER BY x.id", "AND x.id = %s"),
            (DEMO_RESIDENTIAL_ID, sensor_id),
        )
        return rows[0] if rows else None

    def history(self, sensor_id, start, end, limit, offset):
        return self._rows(HISTORY, (DEMO_RESIDENTIAL_ID, sensor_id, start, start, end, end, limit, offset))

    def ping(self):
        self.connection.execute("SELECT 1").fetchone()
