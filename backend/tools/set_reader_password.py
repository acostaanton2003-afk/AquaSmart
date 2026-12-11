"""Interactive administrative password setup. Importing this module never connects."""
import getpass
import hmac
import logging
from pathlib import Path
import sys
import warnings

import psycopg
from psycopg import sql

PROJECT_REF = "edetpdjblacfooheyvsa"
READER_ROLE = "aquasmart_dashboard_reader"
# Pin only the exact hostname copied from this project's Connect / Session Pooler.
# Confirmed by the user from the project dashboard; this is not a secret.
EXPECTED_POOLER_HOST = "aws-2-us-east-1.pooler.supabase.com"

EXPECTED_MARKER = {
    "purpose": "aquasmart-validation-only",
    "project_ref": PROJECT_REF,
    "validation_id": "5f6aeee4-ec86-48d7-9dae-565a7adcbc2c",
    "source_digest": "135f24b9d0e60ad440ba20345a5cf8e5a1814565edfe2feeaff264dd53a76ebc",
    "validated_checks": "69",
    "last_run_id": "ad03de0d-464d-42f4-9b76-37d28e9ffc1b",
}
EXPECTED_ROLE_SETTINGS = {
    "default_transaction_read_only=on",
    "statement_timeout=5s",
    "lock_timeout=2s",
    "idle_in_transaction_session_timeout=15s",
    "search_path=pg_catalog",
}
# PostgreSQL 17 GUCs. All required settings must exist and be settable.
LOG_SETTINGS = {
    "log_statement": "none",
    "log_min_error_statement": "panic",
    "log_min_messages": "fatal",
    "log_duration": "off",
    "log_min_duration_statement": "-1",
    "log_min_duration_sample": "-1",
    "log_transaction_sample_rate": "0",
    "log_parameter_max_length": "0",
    "log_parameter_max_length_on_error": "0",
    "log_statement_stats": "off",
    "log_parser_stats": "off",
    "log_planner_stats": "off",
    "log_executor_stats": "off",
    "track_activities": "off",
    "pg_stat_statements.track": "none",
    "pg_stat_statements.track_utility": "off",
}
OPTIONAL_LOG_SETTINGS = {
    "pgaudit.log": "none",
    "pgaudit.role": "",
    "pgaudit.log_statement": "off",
    "pgaudit.log_parameter": "off",
    "auto_explain.log_min_duration": "-1",
}
IDENTITY_QUERY = """SELECT current_user, session_user, current_database(),
current_setting('session_replication_role'), current_setting('server_version_num')"""
MARKER_QUERY = """SELECT obj_description(n.oid, 'pg_namespace')::jsonb,
pg_get_userbyid(n.nspowner) FROM pg_namespace n WHERE n.nspname = 'aquasmart'"""
ROLE_QUERY = """SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
rolinherit, rolreplication, rolbypassrls, rolconnlimit, rolconfig,
(SELECT count(*) FROM pg_auth_members WHERE member = r.oid OR roleid = r.oid)
FROM pg_roles r WHERE rolname = %s"""
READ_SETTING = "SELECT current_setting(%s, true)"
SET_SETTING = "SELECT set_config(%s, %s, true)"
FAILURE_MESSAGE = (
    "Operación no confirmada. No compartir detalles internos ni reintentar "
    "automáticamente; verificar el estado administrativo del rol."
)


class SetupBlocked(Exception):
    """Safe internal guard; never attach secret values."""


def read_hidden(prompt):
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(prompt)


def validate_destination(host, certificate):
    if not EXPECTED_POOLER_HOST or host != EXPECTED_POOLER_HOST:
        raise SetupBlocked()
    if not certificate.is_absolute() or not certificate.is_file():
        raise SetupBlocked()


def validate_role(connection):
    row = connection.execute(ROLE_QUERY, (READER_ROLE,)).fetchone()
    if (
        row is None
        or tuple(row[:8]) != (False, False, False, False, False, False, False, 5)
        or set(row[8] or ()) != EXPECTED_ROLE_SETTINGS
        or row[9] != 0
    ):
        raise SetupBlocked()


def validate_target(connection):
    identity = connection.execute(IDENTITY_QUERY).fetchone()
    if (
        not identity
        or tuple(identity[:4]) != ("postgres", "postgres", "postgres", "origin")
        or not 170000 <= int(identity[4]) < 180000
    ):
        raise SetupBlocked()
    row = connection.execute(MARKER_QUERY).fetchone()
    if not row or row[1] != "postgres" or not isinstance(row[0], dict):
        raise SetupBlocked()
    if any(str(row[0].get(key)) != value for key, value in EXPECTED_MARKER.items()):
        raise SetupBlocked()
    validate_role(connection)


def verify_logging(connection, settings):
    for name, expected in settings.items():
        actual = connection.execute(READ_SETTING, (name,)).fetchone()[0]
        if actual != expected:
            raise SetupBlocked()


def protect_logging(connection):
    settings = dict(LOG_SETTINGS)
    for name, value in OPTIONAL_LOG_SETTINGS.items():
        if connection.execute(READ_SETTING, (name,)).fetchone()[0] is not None:
            settings[name] = value
    for name, value in settings.items():
        connection.execute(SET_SETTING, (name, value)).fetchone()
    verify_logging(connection, settings)
    return settings


def change_password(connection):
    """One transaction; any guard failure precedes the sensitive statement."""
    # PostgreSQL chooses transaction sampling when a transaction starts.
    # Reject an already sampled configuration before entering the protected block.
    if connection.execute(READ_SETTING, ("log_transaction_sample_rate",)).fetchone()[0] != "0":
        raise SetupBlocked()
    with connection.transaction():
        connection.execute("SET LOCAL statement_timeout = '15s'")
        connection.execute("SET LOCAL lock_timeout = '2s'")
        validate_target(connection)
        protected_settings = protect_logging(connection)
        password = confirmation = verifier = None
        try:
            password = read_hidden("Nueva contraseña del rol dedicado: ")
            confirmation = read_hidden("Repetir contraseña: ")
            if (
                len(password) < 32
                or not password.isascii()
                or not hmac.compare_digest(password, confirmation)
            ):
                raise SetupBlocked()
            verifier = connection.pgconn.encrypt_password(
                password.encode("ascii"), READER_ROLE.encode("ascii"), b"scram-sha-256"
            )
            if not verifier.startswith(b"SCRAM-SHA-256$"):
                raise SetupBlocked()
            # Recheck immediately before sending; never render/print this query.
            verify_logging(connection, protected_settings)
            validate_role(connection)
            connection.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier(READER_ROLE),
                    sql.Literal(verifier.decode("ascii")),
                )
            )
            validate_role(connection)
        finally:
            # Reference release is not secure erasure of Python/libpq memory.
            password = confirmation = verifier = None


def main():
    if not sys.stdin.isatty():
        raise SetupBlocked()
    host = input("Host exacto del Session Pooler: ").strip()
    certificate = Path(input("Ruta absoluta del certificado CA: ").strip())
    validate_destination(host, certificate)
    if input("Confirmar referencia del proyecto: ").strip() != PROJECT_REF:
        raise SetupBlocked()
    admin_password = read_hidden("Contraseña administrativa de postgres: ")
    try:
        with psycopg.connect(
            host=host, port=5432, dbname="postgres",
            user=f"postgres.{PROJECT_REF}", password=admin_password,
            sslmode="verify-full", sslrootcert=str(certificate),
            connect_timeout=10, application_name="aquasmart-password-setup",
            autocommit=True, prepare_threshold=None,
        ) as connection:
            admin_password = None
            change_password(connection)
    finally:
        admin_password = None
    print("Cambio confirmado. El rol permanece en NOLOGIN.")


def run():
    previous_logging_level = logging.root.manager.disable
    logging.disable(sys.maxsize)
    try:
        main()
        return 0
    except (Exception, KeyboardInterrupt):
        # Driver exceptions can contain SQL/verifiers. Never print their contents.
        print(FAILURE_MESSAGE)
        return 1
    finally:
        logging.disable(previous_logging_level)


if __name__ == "__main__":
    sys.exit(run())
