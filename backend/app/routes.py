"""Protected local monitoring API; /health remains independent."""
import os
from secrets import compare_digest
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AwareDatetime, BaseModel, model_validator

from app.config import ConfigurationError, DatabaseSettings
from app.database import DatabaseUnavailable, read_connection
from app.repository import MonitoringRepository
from app.schemas import Alert, DatabaseHealth, History, Incident, MapPoint, Overview, Sector, Sensor, Summary, Tank
from app.service import MonitoringService, ResourceNotFound

bearer = HTTPBearer(auto_error=False)


def require_monitoring_access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    expected = os.environ.get("AQUASMART_MONITORING_TOKEN", "")
    if len(expected) < 32 or not expected.isascii() or expected.startswith("REPLACE_"):
        raise HTTPException(503, "Monitoring unavailable")
    if credentials is None or not compare_digest(credentials.credentials.encode(), expected.encode()):
        raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate": "Bearer"})


router = APIRouter(prefix="/monitoring", tags=["monitoring"], dependencies=[Depends(require_monitoring_access)])


def get_repository():
    try:
        settings = DatabaseSettings.from_environment()
        with read_connection(settings) as connection:
            yield MonitoringRepository(connection)
    except (ConfigurationError, DatabaseUnavailable):
        raise HTTPException(503, "Database unavailable") from None


def get_service(repository: Annotated[MonitoringRepository, Depends(get_repository)]):
    return MonitoringService(repository)


Service = Annotated[MonitoringService, Depends(get_service)]


def get_overview(service: Service):
    try:
        return service.overview()
    except ResourceNotFound:
        raise HTTPException(404, "Demo residential not found") from None


OverviewDependency = Annotated[Overview, Depends(get_overview)]


@router.get("/overview", response_model=Overview)
def overview(data: OverviewDependency):
    return data


@router.get("/summary", response_model=Summary)
def summary(data: OverviewDependency):
    return data.summary


@router.get("/sectors", response_model=list[Sector])
def sectors(data: OverviewDependency):
    return data.sectors


@router.get("/tanks", response_model=list[Tank])
def tanks(data: OverviewDependency):
    return data.tanks


@router.get("/sensors", response_model=list[Sensor])
def sensors(data: OverviewDependency):
    return data.sensors


@router.get("/incidents", response_model=list[Incident])
def incidents(data: OverviewDependency):
    return data.incidents


@router.get("/alerts", response_model=list[Alert])
def alerts(data: OverviewDependency):
    return data.alerts


@router.get("/map", response_model=list[MapPoint])
def map_points(data: OverviewDependency):
    return data.map_points


class HistoryParameters(BaseModel):
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
    limit: Annotated[int, Query(ge=1, le=200)] = 100
    offset: Annotated[int, Query(ge=0, le=10000)] = 0

    @model_validator(mode="after")
    def ordered_range(self):
        if self.start is not None and self.end is not None and self.start > self.end:
            raise ValueError("start must not exceed end")
        return self


@router.get("/sensors/{sensor_id}/readings", response_model=History)
def history(sensor_id: UUID, parameters: Annotated[HistoryParameters, Query()], service: Service):
    try:
        return service.history(sensor_id, parameters.start, parameters.end, parameters.limit, parameters.offset)
    except ResourceNotFound:
        raise HTTPException(404, "Sensor not found") from None


@router.get("/database-health", response_model=DatabaseHealth)
def database_health(repository: Annotated[MonitoringRepository, Depends(get_repository)]):
    repository.ping()
    return DatabaseHealth(status="ok")
