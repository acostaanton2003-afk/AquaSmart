"""Configuration, parameter binding and connection lifecycle without a database."""
from contextlib import contextmanager
from uuid import UUID

import psycopg
import pytest

from app.config import ConfigurationError, DatabaseSettings, PROJECT_REF, READER_ROLE
from app.database import DatabaseUnavailable, read_connection
from app.repository import MonitoringRepository, DEMO_RESIDENTIAL_ID


@pytest.fixture
def environment(monkeypatch, tmp_path):
    for name in list(__import__("os").environ):
        if name.startswith("AQUASMART_DB_"):
            monkeypatch.delenv(name)
    cert = tmp_path / "root.crt"
    cert.write_text("local test certificate placeholder")
    values = {"ENABLED": "true", "HOST": f"db.{PROJECT_REF}.supabase.co", "USER": READER_ROLE,
              "PASSWORD": "fake-test-password", "SSLROOTCERT": str(cert)}
    for key, value in values.items():
        monkeypatch.setenv(f"AQUASMART_DB_{key}", value)
    return values


def test_valid_configuration_and_secret_repr(environment):
    settings = DatabaseSettings.from_environment()
    assert settings.connect_timeout == 5
    assert settings.password not in repr(settings)


@pytest.mark.parametrize(("key", "value"), [
    ("ENABLED", "false"), ("USER", "postgres"), ("USER", "service_role"), ("HOST", "unapproved.example"),
    ("PASSWORD", ""), ("SSLROOTCERT", "missing-certificate"), ("PORT", "invalid"),
    ("CONNECT_TIMEOUT", "0"), ("STATEMENT_TIMEOUT_MS", "999999"),
])
def test_invalid_configuration_is_safe(environment, monkeypatch, key, value):
    monkeypatch.setenv(f"AQUASMART_DB_{key}", value)
    with pytest.raises(ConfigurationError, match="Database configuration unavailable") as error:
        DatabaseSettings.from_environment()
    assert "fake-test-password" not in str(error.value)


def test_pooler_requires_project_qualified_user(environment, monkeypatch):
    monkeypatch.setenv("AQUASMART_DB_HOST", "aws-0-example.pooler.supabase.com")
    with pytest.raises(ConfigurationError):
        DatabaseSettings.from_environment()
    monkeypatch.setenv("AQUASMART_DB_USER", f"{READER_ROLE}.{PROJECT_REF}")
    assert DatabaseSettings.from_environment().user.endswith(PROJECT_REF)


class Connection:
    def __init__(self):
        self.calls = []
        self.closed = False

    def execute(self, query, params=None):
        self.calls.append((query, params))
        return self

    def fetchall(self):
        return []

    def fetchone(self):
        return {"value": 1}


@pytest.mark.parametrize("failure", [False, True])
def test_read_connection_closes_on_success_and_failure(monkeypatch, failure):
    connection = Connection()
    captured = {}
    @contextmanager
    def connect(**kwargs):
        captured.update(kwargs)
        try:
            yield connection
        finally:
            connection.closed = True
    monkeypatch.setattr(psycopg, "connect", connect)
    settings = DatabaseSettings("host", 5432, "reader", "secret", "ca")
    if failure:
        with pytest.raises(DatabaseUnavailable):
            with read_connection(settings):
                raise psycopg.OperationalError("private details")
    else:
        with read_connection(settings) as actual:
            assert actual is connection
    assert connection.closed
    assert captured["sslmode"] == "verify-full"
    assert captured["sslrootcert"] == "ca"
    assert captured["connect_timeout"] == 5
    assert "statement_timeout=5000" in captured["options"]
    assert captured["prepare_threshold"] is None
    assert connection.calls[0][0].endswith("READ ONLY")


def test_repository_snapshot_scopes_every_query():
    connection = Connection()
    result = MonitoringRepository(connection).snapshot()
    assert len(result) == 7
    assert len(connection.calls) == 7
    for query, params in connection.calls:
        assert query.startswith("SELECT")
        assert params == (DEMO_RESIDENTIAL_ID,)
        assert str(DEMO_RESIDENTIAL_ID) not in query
        assert "reporter_id" not in query
        assert "photo_object_path" not in query


def test_history_and_sensor_use_bound_parameters():
    connection = Connection()
    repository = MonitoringRepository(connection)
    sensor = UUID("40000000-0000-4000-8000-000000000011")
    repository.sensor(sensor)
    repository.history(sensor, None, None, 101, 20)
    query, parameters = connection.calls[-1]
    assert parameters == (DEMO_RESIDENTIAL_ID, sensor, None, None, None, None, 101, 20)
    assert query.count("%s") == len(parameters)
    assert str(sensor) not in query
