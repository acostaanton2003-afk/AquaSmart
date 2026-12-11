"""Local API, contracts, validation and service tests; never contact Supabase."""
from copy import deepcopy
from datetime import datetime, timezone
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes import get_repository
from app.service import MonitoringService

RID = UUID("10000000-0000-4000-8000-000000000001")
SID = UUID("20000000-0000-4000-8000-000000000001")
TID = UUID("30000000-0000-4000-8000-000000000001")
SENSOR = UUID("40000000-0000-4000-8000-000000000011")
NOW = datetime(2026, 12, 10, 18, tzinfo=timezone.utc)
TOKEN = "local-test-token-not-a-secret-123456"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


def fixture_data():
    location = {"latitude": 15.5, "longitude": -88.03}
    reading = dict(id=UUID("50000000-0000-4000-8000-000000001100"), sensor_id=SENSOR,
                   value=15, measured_at=NOW, received_at=NOW, source="simulated")
    return {
        "residentials": [dict(id=RID, name="Demo", **location)],
        "sectors": [dict(id=SID, residential_id=RID, name="Sector", **location)],
        "tanks": [dict(id=TID, sector_id=SID, name="Tank", capacity_m3=50, ar_marker_code="demo", **location)],
        "sensors": [dict(id=SENSOR, tank_id=TID, name="Level", measurement_kind="level",
                         flow_role=None, status="enabled", **location)],
        "readings": [reading],
        "incidents": [dict(id=UUID("60000000-0000-4000-8000-000000000001"), sector_id=SID, tank_id=TID,
                           description="Synthetic incident", status="open", created_at=NOW,
                           updated_at=NOW, source="demo_seed", **location)],
        "alerts": [dict(id=UUID("70000000-0000-4000-8000-000000000001"), sensor_id=SENSOR,
                        reading_id=reading["id"], rule_code="low_level", severity="critical",
                        message="Synthetic low level", opened_at=NOW, closed_at=None, source="simulated")],
    }


class FakeRepository:
    def __init__(self):
        self.data = fixture_data()
        self.arguments = None

    def snapshot(self):
        return deepcopy(self.data)

    def sensor(self, sensor_id):
        return next((row for row in self.data["sensors"] if row["id"] == sensor_id), None)

    def history(self, *arguments):
        self.arguments = arguments
        return self.data["readings"]

    def ping(self):
        return None


@pytest.fixture
def api(monkeypatch):
    from app import database as database_module
    monkeypatch.setattr(database_module.psycopg, "connect", lambda **kwargs: pytest.fail("Remote connection forbidden"))
    monkeypatch.setenv("AQUASMART_MONITORING_TOKEN", TOKEN)
    repository = FakeRepository()
    app.dependency_overrides[get_repository] = lambda: repository
    with TestClient(app) as client:
        yield client, repository
    app.dependency_overrides.clear()


@pytest.mark.parametrize("path", ["overview", "summary", "sectors", "tanks", "sensors", "incidents", "alerts", "map", "database-health"])
def test_read_endpoints(api, path):
    client, _ = api
    response = client.get(f"/monitoring/{path}", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()


@pytest.mark.parametrize("header", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "Basic abc"}])
def test_access_denied(api, header):
    client, _ = api
    assert client.get("/monitoring/overview", headers=header).status_code == 401


def test_missing_token_configuration_is_fail_closed(api, monkeypatch):
    monkeypatch.delenv("AQUASMART_MONITORING_TOKEN")
    response = api[0].get("/monitoring/overview", headers=HEADERS)
    assert response.status_code == 503
    assert response.json() == {"detail": "Monitoring unavailable"}


def test_overview_contract_and_private_fields(api):
    client, repository = api
    repository.data["incidents"][0]["reporter_id"] = RID
    repository.data["incidents"][0]["photo_object_path"] = "private/path"
    data = client.get("/monitoring/overview", headers=HEADERS).json()
    assert data["data_source"] == "synthetic"
    assert data["summary"]["active_alerts"] == 1
    assert data["summary"]["open_incidents"] == 1
    assert data["sensors"][0]["unit"] == "%"
    assert data["sensors"][0]["latest_reading"]["value"] == 15
    assert len(data["map_points"]) == 5
    assert "reporter_id" not in data["incidents"][0]
    assert "photo_object_path" not in data["incidents"][0]


def test_missing_readings_are_null_not_fabricated(api):
    client, repository = api
    repository.data["readings"] = []
    repository.data["sensors"][0].update(measurement_kind="flow", flow_role="outlet")
    data = client.get("/monitoring/overview", headers=HEADERS).json()
    assert data["sensors"][0]["latest_reading"] is None
    assert data["sensors"][0]["unit"] == "L/min"
    assert data["summary"]["latest_measured_at"] is None
    assert data["summary"]["sensors_with_readings"] == 0


def test_missing_residential(api):
    client, repository = api
    repository.data["residentials"] = []
    assert client.get("/monitoring/overview", headers=HEADERS).status_code == 404


@pytest.mark.parametrize("query", [
    "limit=0", "limit=201", "offset=-1", "offset=10001", "start=invalid",
    "start=2026-12-10T18:00:00", "start=2026-12-11T00:00:00Z&end=2026-12-10T00:00:00Z",
])
def test_history_rejects_invalid_parameters(api, query):
    assert api[0].get(f"/monitoring/sensors/{SENSOR}/readings?{query}", headers=HEADERS).status_code == 422


def test_history_invalid_uuid(api):
    assert api[0].get("/monitoring/sensors/not-a-uuid/readings", headers=HEADERS).status_code == 422


def test_history_missing_sensor(api):
    assert api[0].get(f"/monitoring/sensors/{RID}/readings", headers=HEADERS).status_code == 404


def test_history_pagination_and_parameter_forwarding(api):
    client, repository = api
    repository.data["readings"] *= 2
    response = client.get(f"/monitoring/sensors/{SENSOR}/readings?limit=1&offset=2&start=2026-12-10T18:00:00Z",
                          headers=HEADERS)
    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["has_more"] is True
    assert repository.arguments == (SENSOR, NOW, None, 2, 2)


def test_disabled_database_does_not_connect_or_leak(api, monkeypatch):
    app.dependency_overrides.clear()
    monkeypatch.delenv("AQUASMART_DB_ENABLED", raising=False)
    response = api[0].get("/monitoring/database-health", headers=HEADERS)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    assert api[0].get("/health").json() == {"status": "ok"}


def test_driver_error_is_sanitized(api, monkeypatch):
    from app import database as database_module
    import psycopg
    from app.config import DatabaseSettings
    app.dependency_overrides.clear()
    monkeypatch.setattr(DatabaseSettings, "from_environment", lambda: DatabaseSettings("host", 5432, "reader", "private", "ca"))
    def fail(**kwargs):
        raise psycopg.OperationalError("password=do-not-display host=private")
    monkeypatch.setattr(database_module.psycopg, "connect", fail)
    response = api[0].get("/monitoring/database-health", headers=HEADERS)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_no_write_route(api):
    assert api[0].post("/monitoring/incidents", headers=HEADERS, json={}).status_code == 405


def test_authorization_header_allowed_only_for_local_origin(api):
    response = api[0].options("/monitoring/overview", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization",
    })
    assert response.status_code == 200
