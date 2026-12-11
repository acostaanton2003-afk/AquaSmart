"""Small monitoring transformations; no anomaly detection or fabricated values."""
from app.schemas import (
    Alert, History, Incident, MapPoint, Overview, Reading, Residential, Sector, Sensor, Summary, Tank,
)


class ResourceNotFound(Exception):
    pass


def measurement_unit(kind):
    return "%" if kind == "level" else "L/min"


class MonitoringService:
    def __init__(self, repository):
        self.repository = repository

    def overview(self):
        data = self.repository.snapshot()
        if not data["residentials"]:
            raise ResourceNotFound()
        residential = Residential(**data["residentials"][0])
        sectors = [Sector(**row) for row in data["sectors"]]
        tanks = [Tank(**row) for row in data["tanks"]]
        readings = {row["sensor_id"]: Reading(**row) for row in data["readings"]}
        sensors = [Sensor(**row, unit=measurement_unit(row["measurement_kind"]),
                          latest_reading=readings.get(row["id"])) for row in data["sensors"]]
        incidents = [Incident(**row) for row in data["incidents"]]
        alerts = [Alert(**row) for row in data["alerts"]]
        rank = {"normal": 0, "warning": 1, "critical": 2}
        states = {}
        messages = {}
        for alert in alerts:
            if alert.closed_at is None:
                state = "critical" if alert.severity == "critical" else "warning"
                if rank[state] > rank[states.get(alert.sensor_id, "normal")]:
                    states[alert.sensor_id] = state
                messages.setdefault(alert.sensor_id, []).append(alert.message)
        for sensor in sensors:
            states[sensor.tank_id] = max(states.get(sensor.tank_id, "normal"), states.get(sensor.id, "normal"), key=rank.get)
            messages.setdefault(sensor.tank_id, []).extend(messages.get(sensor.id, []))
        for tank in tanks:
            states[tank.sector_id] = max(states.get(tank.sector_id, "normal"), states.get(tank.id, "normal"), key=rank.get)
            messages.setdefault(tank.sector_id, []).extend(messages.get(tank.id, []))
        points = []
        for kind, rows in (("residential", [residential]), ("sector", sectors), ("tank", tanks),
                           ("sensor", sensors), ("incident", incidents)):
            for row in rows:
                state = states.get(row.id, "normal")
                description = " · ".join(messages.get(row.id, [])) or "Ubicación demostrativa · sin alertas activas asociadas"
                if kind == "incident":
                    state = "normal" if row.status == "resolved" else "warning"
                    description = {"open": "Incidente abierto", "in_progress": "Incidente en progreso", "resolved": "Incidente resuelto"}[row.status]
                points.append(MapPoint(id=row.id, kind=kind, label=(row.title or row.description) if kind == "incident" else row.name,
                                       latitude=row.latitude, longitude=row.longitude, status=state, description=description))
        summary = Summary(
            residential=residential, sectors=len(sectors), tanks=len(tanks), sensors=len(sensors),
            sensors_with_readings=sum(sensor.latest_reading is not None for sensor in sensors),
            open_incidents=sum(item.status != "resolved" for item in incidents),
            active_alerts=sum(item.closed_at is None for item in alerts),
            latest_measured_at=max((r.measured_at for r in readings.values()), default=None),
        )
        return Overview(summary=summary, sectors=sectors, tanks=tanks, sensors=sensors,
                        incidents=incidents, alerts=alerts, map_points=points)

    def history(self, sensor_id, start, end, limit, offset):
        sensor = self.repository.sensor(sensor_id)
        if sensor is None:
            raise ResourceNotFound()
        rows = self.repository.history(sensor_id, start, end, limit + 1, offset)
        return History(sensor_id=sensor_id, unit=measurement_unit(sensor["measurement_kind"]),
                       items=[Reading(**row) for row in rows[:limit]], limit=limit,
                       offset=offset, has_more=len(rows) > limit)
