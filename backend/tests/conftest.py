"""Every test gets its own database, including tests that instantiate Simulation directly."""
import pytest
from app.simulation import get_simulation


@pytest.fixture(autouse=True)
def isolated_incident_database(tmp_path, monkeypatch):
    monkeypatch.setenv("AQUASMART_LOCAL_DATA_DIR", str(tmp_path / ".aquasmart"))
    get_simulation.cache_clear()
    yield
    get_simulation.cache_clear()
