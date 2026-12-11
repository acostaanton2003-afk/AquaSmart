"""Short, verified TLS connections; one read-only snapshot per request."""
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app.config import DatabaseSettings


class DatabaseUnavailable(Exception):
    """Safe boundary for operational database failures."""


@contextmanager
def read_connection(settings: DatabaseSettings):
    try:
        with psycopg.connect(
            host=settings.host, port=settings.port, dbname="postgres",
            user=settings.user, password=settings.password,
            sslmode="verify-full", sslrootcert=settings.root_cert,
            connect_timeout=settings.connect_timeout, row_factory=dict_row,
            application_name="aquasmart-readonly", prepare_threshold=None,
            options=f"-c statement_timeout={settings.statement_timeout_ms} -c lock_timeout=2000 -c idle_in_transaction_session_timeout=15000",
        ) as connection:
            # This is the first statement; do not allow accidental application writes.
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            yield connection
    except psycopg.Error:
        # Neither driver messages nor connection parameters cross the HTTP boundary.
        raise DatabaseUnavailable("Database unavailable") from None
