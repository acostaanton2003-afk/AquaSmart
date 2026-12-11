"""Loopback-only report API; bounded JSON avoids adding multipart dependencies."""
import json
import os
from uuid import UUID
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import ValidationError
from app.incident_reports import ReportCreate, StatusChange, sanitize_photo
from app.schemas import IncidentDetail
from app.simulation import get_simulation

router = APIRouter(prefix="/monitoring/incidents", tags=["local reports"])


def require_local(request, response):
    if os.environ.get("AQUASMART_DATA_SOURCE") != "local":
        raise HTTPException(503, "Local reports unavailable")
    if not request.client or request.client.host not in ("127.0.0.1", "::1"):
        raise HTTPException(403, "Loopback access required")
    if request.headers.get("origin") not in (None, "http://127.0.0.1:5173", "http://localhost:5173"):
        raise HTTPException(403, "Origin not allowed")
    response.headers["X-AquaSmart-Source"] = "local"
    response.headers["Cache-Control"] = "no-store"


async def read_command(request, model):
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        raise HTTPException(415, "Se requiere JSON.")
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > 3_000_000:
            raise HTTPException(413, "Solicitud demasiado grande.")
        payload.extend(chunk)
    try:
        return model.model_validate(json.loads(payload))
    except (ValidationError, ValueError, UnicodeError):
        # Never echo request data, especially base64 photo bytes.
        raise HTTPException(422, "Revisa los campos obligatorios, formatos y límites del reporte.") from None


@router.post("", response_model=IncidentDetail, status_code=201)
async def create_report(request: Request, response: Response):
    require_local(request, response)
    command = await read_command(request, ReportCreate)
    photo = sanitize_photo(command.photo_base64)
    engine = get_simulation()
    with engine._lock:
        return engine.reports.create(command, engine._data, photo)


@router.get("/{incident_id}", response_model=IncidentDetail)
def incident_detail(incident_id: UUID, request: Request, response: Response):
    require_local(request, response)
    engine = get_simulation()
    with engine._lock:
        return engine.reports.detail(incident_id, engine._data)


@router.patch("/{incident_id}/status", response_model=IncidentDetail)
async def change_status(incident_id: UUID, request: Request, response: Response):
    require_local(request, response)
    command = await read_command(request, StatusChange)
    engine = get_simulation()
    with engine._lock:
        return engine.reports.change_status(incident_id, command, engine._data)


@router.get("/{incident_id}/photo")
def incident_photo(incident_id: UUID, request: Request, response: Response):
    require_local(request, response)
    engine = get_simulation()
    with engine._lock:
        photo = engine.reports.photos.get(incident_id)
    if photo is None:
        raise HTTPException(404, "Fotografía no disponible.")
    return Response(photo, media_type="image/jpeg", headers={
        "X-AquaSmart-Source": "local", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
        "Content-Disposition": f'inline; filename="{incident_id}.jpg"',
    })
