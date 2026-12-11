"""Synthetic images and local HTTP lifecycle; never use real photos or remote storage."""
import base64
from io import BytesIO
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image
from app.main import app
from app.simulation import get_simulation
from app.incident_reports import IncidentReports, MAX_LOCAL_REPORTS, sanitize_photo


def photo_bytes(format="PNG", size=(32, 24)):
    stream = BytesIO()
    image = Image.new("RGB", size, "#2196cc")
    image.save(stream, format=format)
    return stream.getvalue()


@pytest.fixture
def api(monkeypatch):
    import psycopg
    monkeypatch.setenv("AQUASMART_DATA_SOURCE", "local")
    monkeypatch.setattr(psycopg, "connect", lambda **kwargs: pytest.fail("Remote connection forbidden"))
    engine = get_simulation()
    engine.reports = IncidentReports()
    engine.reset()
    with TestClient(app, client=("127.0.0.1", 50100)) as client:
        yield client, engine
    engine.reports = IncidentReports()
    engine.reset()


def payload(engine, photo=True):
    data = engine.snapshot()
    tank = data["tanks"][0]
    return {"title": "Posible fuga demostrativa", "description": "Observación sintética, requiere verificación humana.",
            "category": "possible_leak", "sector_id": str(tank["sector_id"]), "tank_id": str(tank["id"]),
            "latitude": tank["latitude"], "longitude": tank["longitude"],
            "photo_base64": base64.b64encode(photo_bytes()).decode() if photo else None}


def test_complete_report_photo_status_map_and_reset(api):
    client, engine = api
    response = client.post("/monitoring/incidents", json=payload(engine))
    assert response.status_code == 201
    report = response.json()
    assert report["has_photo"] is True and report["status"] == "open"
    assert "photo_base64" not in response.text and "reporter_id" not in response.text
    identifier = report["id"]
    image = client.get(f"/monitoring/incidents/{identifier}/photo")
    assert image.headers["content-type"] == "image/jpeg"
    assert image.headers["cache-control"] == "no-store"
    with Image.open(BytesIO(image.content)) as decoded:
        assert decoded.format == "JPEG" and not decoded.getexif()
    assert client.get("/monitoring/overview").json()["summary"]["open_incidents"] == 3
    point = next(point for point in client.get("/monitoring/map").json() if point["id"] == identifier)
    assert point["status"] == "warning" and point["label"] == report["title"]
    for current, following in [("open", "in_progress"), ("in_progress", "resolved")]:
        changed = client.patch(f"/monitoring/incidents/{identifier}/status", json={"status": following, "expected_status": current})
        assert changed.status_code == 200
    detail = client.get(f"/monitoring/incidents/{identifier}").json()
    assert [event["status"] for event in detail["history"]] == ["open", "in_progress", "resolved"]
    assert client.get("/monitoring/overview").json()["summary"]["open_incidents"] == 2
    assert next(point for point in client.get("/monitoring/map").json() if point["id"] == identifier)["status"] == "normal"
    client.post("/monitoring/simulation", json={"action": "reset"})
    assert client.get(f"/monitoring/incidents/{identifier}").json()["status"] == "resolved"
    assert client.get(f"/monitoring/incidents/{identifier}/photo").status_code == 200


def test_alert_context_is_validated_and_survives_reset(api):
    client, engine = api
    client.post("/monitoring/simulation", json={"action": "start", "scenario": "low_level"})
    alert = next(item for item in engine.snapshot()["alerts"] if item["closed_at"] is None)
    command = payload(engine, False)
    command["alert_id"] = str(alert["id"])
    response = client.post("/monitoring/incidents", json=command)
    assert response.status_code == 201
    client.post("/monitoring/simulation", json={"action": "reset"})
    detail = client.get("/monitoring/incidents/" + response.json()["id"]).json()
    assert detail["alert_context"] == alert["message"]
    command["tank_id"] = str(engine.snapshot()["tanks"][1]["id"])
    assert client.post("/monitoring/incidents", json=command).status_code in (409, 422)


@pytest.mark.parametrize("field,value", [("title", "     "), ("category", "invalid"), ("latitude", 0), ("photo_base64", "NOT-AN-IMAGE")])
def test_invalid_report_never_commits(api, field, value):
    client, engine = api
    command = payload(engine, False)
    command[field] = value
    assert client.post("/monitoring/incidents", json=command).status_code == 422
    assert not engine.reports.reports


def test_invalid_body_does_not_echo_photo_and_size_is_bounded(api):
    client, engine = api
    private = "FAKE-PHOTO-NOT-A-SECRET"
    response = client.post("/monitoring/incidents", json={"photo_base64": private})
    assert response.status_code == 422 and private not in response.text
    assert client.post("/monitoring/incidents", content=b"x" * 3_000_001, headers={"Content-Type": "application/json"}).status_code == 413


def test_report_limit_and_stale_status_guard(api):
    client, engine = api
    for _ in range(MAX_LOCAL_REPORTS):
        assert client.post("/monitoring/incidents", json=payload(engine, False)).status_code == 201
    assert client.post("/monitoring/incidents", json=payload(engine, False)).status_code == 409
    identifier = str(next(iter(engine.reports.reports)))
    assert client.patch(f"/monitoring/incidents/{identifier}/status", json={"status": "resolved", "expected_status": "open"}).status_code == 409


def test_report_controls_reject_remote_source_and_origin(api, monkeypatch):
    client, engine = api
    assert client.post("/monitoring/incidents", json=payload(engine), headers={"Origin": "https://example.org"}).status_code == 403
    monkeypatch.setenv("AQUASMART_DATA_SOURCE", "data_api")
    assert client.post("/monitoring/incidents", json=payload(engine)).status_code == 503


@pytest.mark.parametrize("content", [b"<svg></svg>", photo_bytes("GIF"), b"not an image", photo_bytes()[:20],
    base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAGUlEQVR4nGNkYPjPQApgIkn1qIZRDUNKAwA/4QEfW+aeJAAAAABJRU5ErkJggg==")])
def test_image_bytes_not_extension_determine_validity(content):
    with pytest.raises(HTTPException):
        sanitize_photo(base64.b64encode(content).decode())


def test_image_dimensions_and_metadata_are_sanitized():
    with pytest.raises(HTTPException):
        sanitize_photo(base64.b64encode(photo_bytes(size=(4097, 1))).decode())
    source = BytesIO()
    image = Image.new("RGB", (20, 20), "blue")
    exif = Image.Exif()
    exif[315] = "SYNTHETIC-TEST-AUTHOR"
    image.save(source, "JPEG", exif=exif)
    clean = sanitize_photo(base64.b64encode(source.getvalue()).decode())
    with Image.open(BytesIO(clean)) as decoded:
        assert not decoded.getexif()
