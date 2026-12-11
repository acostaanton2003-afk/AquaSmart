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
        points = []
        for kind, rows in (("residential", [residential]), ("sector", sectors), ("tank", tanks),
                           ("sensor", sensors), ("incident", incidents)):
            points.extend(MapPoint(id=row.id, kind=kind, label=row.description if kind == "incident" else row.name,
                                   latitude=row.latitude, longitude=row.longitude) for row in rows)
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
