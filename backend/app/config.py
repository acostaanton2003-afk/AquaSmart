"""Private process configuration. Nothing connects during import or /health."""
import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_REF = "edetpdjblacfooheyvsa"
READER_ROLE = "aquasmart_dashboard_reader"


class ConfigurationError(Exception):
    """Configuration is unavailable; never include secret values."""


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    root_cert: str
    connect_timeout: int = 5
    statement_timeout_ms: int = 5000

    @classmethod
    def from_environment(cls):
        try:
            if os.environ.get("AQUASMART_DB_ENABLED") != "true":
                raise ValueError()
            host = os.environ["AQUASMART_DB_HOST"]
            user = os.environ["AQUASMART_DB_USER"]
            direct = host == f"db.{PROJECT_REF}.supabase.co" and user == READER_ROLE
            pooled = host.endswith(".pooler.supabase.com") and user == f"{READER_ROLE}.{PROJECT_REF}"
            cert = os.environ["AQUASMART_DB_SSLROOTCERT"]
            password = os.environ["AQUASMART_DB_PASSWORD"]
            port = int(os.environ.get("AQUASMART_DB_PORT", "5432"))
            timeout = int(os.environ.get("AQUASMART_DB_CONNECT_TIMEOUT", "5"))
            statement = int(os.environ.get("AQUASMART_DB_STATEMENT_TIMEOUT_MS", "5000"))
            if not (direct or pooled) or not password or not Path(cert).is_file():
                raise ValueError()
            if not (1 <= port <= 65535 and 1 <= timeout <= 15 and 100 <= statement <= 15000):
                raise ValueError()
            return cls(host, port, user, password, cert, timeout, statement)
        except (KeyError, ValueError, OSError):
            raise ConfigurationError("Database configuration unavailable") from None
