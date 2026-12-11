"""Public monitoring contracts; no reporter identity or storage paths."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel


class Location(BaseModel):
    latitude: float
    longitude: float


class Residential(Location):
    id: UUID
    name: str


class Sector(Residential):
    residential_id: UUID


class Tank(Residential):
    sector_id: UUID
    capacity_m3: float
    ar_marker_code: str | None


class Reading(BaseModel):
    id: UUID
    sensor_id: UUID
    value: float
    measured_at: AwareDatetime
    received_at: AwareDatetime
    source: Literal["simulated"]
    origin: Literal["historical", "simulation"] = "historical"


class Sensor(Residential):
    tank_id: UUID
    measurement_kind: Literal["level", "flow"]
    flow_role: Literal["inlet", "outlet"] | None
    status: Literal["enabled", "disabled"]
    unit: Literal["%", "L/min"]
    latest_reading: Reading | None = None
    telemetry_status: Literal["historical", "online", "offline", "pending"] = "historical"


class Incident(Location):
    id: UUID
    sector_id: UUID
    tank_id: UUID | None
    description: str
    status: Literal["open", "in_progress", "resolved"]
    created_at: AwareDatetime
    updated_at: AwareDatetime
    source: Literal["demo_seed", "local_report"]
    title: str | None = None
    category: str | None = None
    has_photo: bool = False
    related_alert_id: UUID | None = None
    alert_context: str | None = None


class IncidentEvent(BaseModel):
    status: Literal["open", "in_progress", "resolved"]
    created_at: AwareDatetime


class IncidentDetail(Incident):
    history: list[IncidentEvent]


class Alert(BaseModel):
    id: UUID
    sensor_id: UUID
    reading_id: UUID | None
    rule_code: Literal["low_level", "possible_leak", "sensor_offline", "flow_imbalance"]
    severity: Literal["warning", "critical"]
    message: str
    opened_at: AwareDatetime
    closed_at: AwareDatetime | None
    source: Literal["simulated"]
    origin: Literal["historical", "simulation"] = "historical"


class MapPoint(Location):
    id: UUID
    kind: Literal["residential", "sector", "tank", "sensor", "incident"]
    label: str
    status: Literal["normal", "warning", "critical"] = "normal"
    description: str = "Ubicación demostrativa"


class Summary(BaseModel):
    residential: Residential
    sectors: int
    tanks: int
    sensors: int
    sensors_with_readings: int
    open_incidents: int
    active_alerts: int
    latest_measured_at: datetime | None


class Overview(BaseModel):
    data_source: Literal["synthetic"] = "synthetic"
    incident_storage: Literal["sqlite"] | None = None
    summary: Summary
    sectors: list[Sector]
    tanks: list[Tank]
    sensors: list[Sensor]
    incidents: list[Incident]
    alerts: list[Alert]
    map_points: list[MapPoint]


class History(BaseModel):
    data_source: Literal["synthetic"] = "synthetic"
    sensor_id: UUID
    unit: Literal["%", "L/min"]
    items: list[Reading]
    limit: int
    offset: int
    has_more: bool


class DatabaseHealth(BaseModel):
    status: Literal["ok"]
