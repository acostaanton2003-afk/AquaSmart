"""Real seed-to-service-to-HTTP integration without remote credentials."""
from fastapi.testclient import TestClient
import psycopg
import pytest

from app.demo_seed import EXPECTED_COUNTS, load_demo_seed
from app.local_repository import LocalMonitoringRepository
from app.main import app

SENSOR = "40000000-0000-4000-8000-000000000011"
EMPTY_SENSOR = "40000000-0000-4000-8000-000000000033"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AQUASMART_DATA_SOURCE", "local")
    for name in list(__import__("os").environ):
        if name.startswith("AQUASMART_DB_") or name == "AQUASMART_MONITORING_TOKEN":
            monkeypatch.delenv(name)
    def forbidden(**kwargs):
        pytest.fail("Local mode must never connect remotely")
    monkeypatch.setattr(psycopg, "connect", forbidden)
    with TestClient(app) as api:
        yield api


def test_original_seed_expands_to_76_records_and_incident_projection():
    data = load_demo_seed()
    assert {table: len(rows) for table, rows in data.items()} == EXPECTED_COUNTS
    assert sum(map(len, data.values())) == 76
    assert [row["status"] for row in data["incidents"]] == ["open", "in_progress", "resolved"]
    assert data["incident_events"][0]["id"] == data["incidents"][0]["id"]


def test_real_local_overview_and_privacy(client):
    response = client.get("/monitoring/overview")
    assert response.status_code == 200
    assert response.headers["X-AquaSmart-Source"] == "local"
    data = response.json()
    assert data["data_source"] == "synthetic"
    assert data["summary"] == {
        "residential": {"id": "10000000-0000-4000-8000-000000000001", "name": "Residencial Demo Aqua",
                        "latitude": 15.5, "longitude": -88.03},
        "sectors": 3, "tanks": 3, "sensors": 9, "sensors_with_readings": 8,
        "open_incidents": 2, "active_alerts": 3, "latest_measured_at": "2026-12-10T18:00:25Z",
    }
    assert len(data["map_points"]) == 19
    for private_field in ("reporter_id", "photo_object_path", "actor_id", '"evidence"', "incident_events"):
        assert private_field not in response.text
    assert data["sensors"][0]["latest_reading"]["value"] == 15
    assert data["sensors"][-1]["latest_reading"] is None


@pytest.mark.parametrize("path,count", [
    ("sectors", 3), ("tanks", 3), ("sensors", 9), ("alerts", 3), ("incidents", 3), ("map", 19),
])
def test_local_list_endpoints(client, path, count):
    response = client.get("/monitoring/" + path)
    assert response.status_code == 200
    assert len(response.json()) == count


def test_history_pagination_bounds_and_missing_samples(client):
    path = f"/monitoring/sensors/{SENSOR}/readings"
    first = client.get(path + "?limit=2").json()
    assert [row["value"] for row in first["items"]] == [15, 16]
    assert first["has_more"] is True
    assert [row["value"] for row in client.get(path + "?limit=2&offset=2").json()["items"]] == [17, 18]
    bounded = client.get(path + "?start=2026-12-10T18:00:05Z&end=2026-12-10T18:00:10Z").json()
    assert [row["value"] for row in bounded["items"]] == [18, 35]
    empty = client.get(f"/monitoring/sensors/{EMPTY_SENSOR}/readings").json()
    assert empty["items"] == [] and empty["has_more"] is False
    assert client.get(path + "?limit=0").status_code == 422
    assert client.get("/monitoring/sensors/10000000-0000-4000-8000-000000000001/readings").status_code == 404


def test_all_histories_expose_48_readings(client):
    sensors = client.get("/monitoring/sensors").json()
    total = sum(len(client.get(f"/monitoring/sensors/{sensor['id']}/readings").json()["items"])
                for sensor in sensors)
    assert total == 48


def test_repository_returns_copies_not_mutable_cached_data():
    repository = LocalMonitoringRepository()
    repository.snapshot()["sensors"][0]["name"] = "changed"
    assert repository.snapshot()["sensors"][0]["name"] == "Nivel"


@pytest.mark.parametrize("source", ["data_api", "postgres", "LOCAL", "typo"])
def test_nonlocal_source_never_gets_local_auth_bypass(client, monkeypatch, source):
    monkeypatch.setenv("AQUASMART_DATA_SOURCE", source)
    assert client.get("/monitoring/overview").status_code == 503
    assert client.get("/health").json() == {"status": "ok"}


def test_legacy_db_settings_cannot_enable_a_connection(client, monkeypatch):
    monkeypatch.setenv("AQUASMART_DB_ENABLED", "true")
    assert client.get("/monitoring/overview").status_code == 200
    assert client.get("/monitoring/database-health").json() == {"status": "ok"}
    assert client.post("/monitoring/incidents", json={}).status_code == 405


def test_unset_source_is_disabled(client, monkeypatch):
    monkeypatch.delenv("AQUASMART_DATA_SOURCE")
    assert client.get("/monitoring/overview").status_code == 503


def test_browser_can_read_the_local_source_header(client):
    response = client.get("/monitoring/overview", headers={"Origin": "http://127.0.0.1:5173"})
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    assert "X-AquaSmart-Source" in response.headers["access-control-expose-headers"]
