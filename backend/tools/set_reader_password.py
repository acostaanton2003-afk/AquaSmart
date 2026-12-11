"""Interactive administrative password setup. Importing this module never connects."""
import argparse
import getpass
import hmac
import logging
import re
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
(SELECT count(*) FROM pg_auth_members m
 WHERE m.member = r.oid
 OR (m.roleid = r.oid AND NOT (
     m.member = (SELECT oid FROM pg_roles WHERE rolname = 'postgres')
     AND m.admin_option AND NOT m.inherit_option AND NOT m.set_option
 )))
FROM pg_roles r WHERE rolname = %s"""
READ_SETTING = "SELECT current_setting(%s, true)"
SET_SETTING = "SELECT set_config(%s, %s, true)"
FAILURE_MESSAGE = (
    "Operación no confirmada. No compartir detalles internos ni reintentar "
    "automáticamente; verificar el estado administrativo del rol."
)


class SetupBlocked(Exception):
    """Safe internal guard; never attach secret values."""


class RoleMismatch(SetupBlocked):
    """Store only an attribute name and already-sanitized diagnostic values."""

    def __init__(self, field, expected, observed):
        self.field = field
        self.expected = expected
        self.observed = observed
        super().__init__()


def safe_role_value(value):
    if type(value) in (bool, int) or value is None:
        return str(value)
    if isinstance(value, str) and (
        value in ("on", "off", "pg_catalog")
        or re.fullmatch(r"[0-9]+(?:ms|s|min|h)?", value)
    ):
        return value
    return "valor omitido (tipo o contenido inesperado)"


SHOW_ASTERISKS = False
PROGRESS = {"stage": "inicio", "setting": None}


def set_stage(name, setting=None):
    PROGRESS.update(stage=name, setting=setting)


def read_masked_console(prompt, read_char, write):
    """Windows console input with stars; never echo the actual characters."""
    write(prompt)
    characters = []
    try:
        while True:
            character = read_char()
            if character in ("\r", "\n"):
                return "".join(characters)
            if character == "\x03":
                raise KeyboardInterrupt()
            if character in ("\x00", "\xe0"):
                read_char()  # Second code of a Windows special key.
                raise SetupBlocked()  # Never silently alter a pasted password.
            elif character in ("\b", "\x7f"):
                if characters:
                    characters.pop()
                    write("\b \b")
            elif not character or not character.isprintable():
                raise SetupBlocked()
            else:
                characters.append(character)
                write("*")
    finally:
        write("\n")


def classify_error(error):
    """Inspect driver text privately; return only fixed categories."""
    if isinstance(error, (KeyboardInterrupt, EOFError, getpass.GetPassWarning)):
        return "entrada"
    if isinstance(error, SetupBlocked):
        return "entrada" if PROGRESS["stage"].startswith(("entrada", "prueba-entrada")) else "guarda"
    state = getattr(error, "sqlstate", None)
    if state and state.startswith("28"):
        return "autenticacion"
    if state == "42501":
        return "permisos"
    if isinstance(error, psycopg.Error) and PROGRESS["stage"] == "conexion":
        message = str(error).lower()
        if any(term in message for term in (
            "certificate verify failed", "root certificate", "ssl error",
            "certificate validation", "server does not support ssl",
        )):
            return "tls"
        if "password authentication failed" in message:
            return "autenticacion"
        if "tenant or user not found" in message:
            return "ruta-pooler"
        if any(term in message for term in (
            "could not translate host", "name or service not known", "getaddrinfo",
            "connection refused", "timeout expired", "connection timed out",
            "network is unreachable",
        )):
            return "conectividad"
        return "conexion-no-clasificada"
    return "postgresql" if isinstance(error, psycopg.Error) else "interno"


def print_diagnostic(error):
    print(FAILURE_MESSAGE)
    print("Etapa:", PROGRESS["stage"], "| Categoría:", classify_error(error))
    if PROGRESS["setting"] in {*LOG_SETTINGS, *OPTIONAL_LOG_SETTINGS}:
        print("Ajuste:", PROGRESS["setting"])
    if PROGRESS["stage"] == "marcador" and PROGRESS["setting"] in EXPECTED_MARKER:
        print("Campo:", PROGRESS["setting"])
    if isinstance(error, RoleMismatch):
        print("Atributo:", error.field)
        print("Esperado:", error.expected, "| Observado:", error.observed)
    state = getattr(error, "sqlstate", None)
    if isinstance(state, str) and re.fullmatch(r"[0-9A-Z]{5}", state):
        print("SQLSTATE:", state)


def write_console_feedback(text):
    sys.stderr.write(text)
    sys.stderr.flush()


def read_hidden(prompt):
    if SHOW_ASTERISKS:
        if sys.platform != "win32" or not sys.stdin.isatty() or not sys.stderr.isatty():
            raise SetupBlocked()
        import msvcrt
        try:
            value = read_masked_console(prompt, msvcrt.getwch, write_console_feedback)
        finally:
            # Do not leave a pasted second line waiting for PowerShell.
            while msvcrt.kbhit():
                msvcrt.getwch()
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass(prompt)
    if not value or not all(character.isprintable() for character in value):
        raise SetupBlocked()
    return value


def validate_destination(host, certificate):
    set_stage("destino-host")
    if not EXPECTED_POOLER_HOST or host != EXPECTED_POOLER_HOST:
        raise SetupBlocked()
    set_stage("destino-certificado")
    if not certificate.is_absolute() or not certificate.is_file():
        raise SetupBlocked()


def validate_role(connection):
    set_stage("rol")
    row = connection.execute(ROLE_QUERY, (READER_ROLE,)).fetchone()
    if row is None:
        raise RoleMismatch("rol", "existente", "ausente")
    attributes = (
        ("rolcanlogin", False), ("rolsuper", False), ("rolcreatedb", False),
        ("rolcreaterole", False), ("rolinherit", False), ("rolreplication", False),
        ("rolbypassrls", False), ("rolconnlimit", 5),
    )
    for index, (name, expected) in enumerate(attributes):
        observed = row[index]
        if type(observed) is not type(expected) or observed != expected:
            raise RoleMismatch(name, str(expected), safe_role_value(observed))
    if type(row[9]) is not int or row[9] != 0:
        raise RoleMismatch("unexpected_memberships", "0", safe_role_value(row[9]))
    validate_role_settings(row[8])


def validate_role_settings(entries):
    """Ignore array order only; retain exact values and reject extra settings."""
    if not isinstance(entries, (list, tuple)):
        raise RoleMismatch("rolconfig", "arreglo de texto", "ausente o tipo inesperado")
    observed = {}
    for entry in entries:
        if not isinstance(entry, str) or "=" not in entry:
            raise RoleMismatch("rolconfig", "entradas nombre=valor", "formato inesperado")
        name, value = entry.split("=", 1)
        if name in observed:
            raise RoleMismatch("rolconfig", "sin duplicados", "entrada duplicada")
        observed[name] = value
    expected = dict(entry.split("=", 1) for entry in sorted(EXPECTED_ROLE_SETTINGS))
    for name, value in expected.items():
        if name not in observed:
            raise RoleMismatch("rolconfig." + name, value, "ausente")
        if observed[name] != value:
            raise RoleMismatch("rolconfig." + name, value, safe_role_value(observed[name]))
    extra_count = len(observed.keys() - expected.keys())
    if extra_count:
        raise RoleMismatch("rolconfig.additional_settings", "0", str(extra_count))


def validate_target(connection):
    set_stage("identidad")
    identity = connection.execute(IDENTITY_QUERY).fetchone()
    if (
        not identity
        or tuple(identity[:4]) != ("postgres", "postgres", "postgres", "origin")
        or not 170000 <= int(identity[4]) < 180000
    ):
        raise SetupBlocked()
    set_stage("marcador")
    row = connection.execute(MARKER_QUERY).fetchone()
    if not row or row[1] != "postgres" or not isinstance(row[0], dict):
        raise SetupBlocked()
    for key, value in EXPECTED_MARKER.items():
        set_stage("marcador", key)
        if str(row[0].get(key)) != value:
            raise SetupBlocked()
    validate_role(connection)


def verify_logging(connection, settings):
    for name, expected in settings.items():
        set_stage("registros-verificacion", name)
        actual = connection.execute(READ_SETTING, (name,)).fetchone()[0]
        if actual != expected:
            raise SetupBlocked()


def protect_logging(connection):
    settings = dict(LOG_SETTINGS)
    for name, value in OPTIONAL_LOG_SETTINGS.items():
        set_stage("registros-inventario", name)
        if connection.execute(READ_SETTING, (name,)).fetchone()[0] is not None:
            settings[name] = value
    for name, value in settings.items():
        set_stage("registros-aplicacion", name)
        connection.execute(SET_SETTING, (name, value)).fetchone()
    verify_logging(connection, settings)
    return settings


def change_password(connection):
    """One transaction; any guard failure precedes the sensitive statement."""
    # PostgreSQL chooses transaction sampling when a transaction starts.
    # Reject an already sampled configuration before entering the protected block.
    set_stage("muestreo-previo", "log_transaction_sample_rate")
    if connection.execute(READ_SETTING, ("log_transaction_sample_rate",)).fetchone()[0] != "0":
        raise SetupBlocked()
    set_stage("transaccion")
    with connection.transaction():
        connection.execute("SET LOCAL statement_timeout = '15s'")
        connection.execute("SET LOCAL lock_timeout = '2s'")
        validate_target(connection)
        protected_settings = protect_logging(connection)
        password = confirmation = verifier = None
        try:
            set_stage("entrada-nueva")
            password = read_hidden("Nueva contraseña del rol dedicado: ")
            confirmation = read_hidden("Repetir contraseña: ")
            if (
                len(password) < 32
                or not password.isascii()
                or not hmac.compare_digest(password, confirmation)
            ):
                raise SetupBlocked()
            set_stage("scram-local")
            verifier = connection.pgconn.encrypt_password(
                password.encode("ascii"), READER_ROLE.encode("ascii"), b"scram-sha-256"
            )
            if not verifier.startswith(b"SCRAM-SHA-256$"):
                raise SetupBlocked()
            # Recheck immediately before sending; never render/print this query.
            verify_logging(connection, protected_settings)
            validate_role(connection)
            set_stage("cambio-contrasena")
            connection.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier(READER_ROLE),
                    sql.Literal(verifier.decode("ascii")),
                )
            )
            validate_role(connection)
            set_stage("confirmacion-transaccion")
        finally:
            # Reference release is not secure erasure of Python/libpq memory.
            password = confirmation = verifier = None


def diagnose(connection):
    """Read-only inspection: never set_config, generate SCRAM or ALTER ROLE."""
    set_stage("diagnostico-lectura")
    ready = True
    with connection.transaction():
        connection.execute("SET TRANSACTION READ ONLY")
        validate_target(connection)
        for name, expected in {**LOG_SETTINGS, **OPTIONAL_LOG_SETTINGS}.items():
            set_stage("registros-diagnostico", name)
            value = connection.execute(READ_SETTING, (name,)).fetchone()[0]
            if value is None and name in OPTIONAL_LOG_SETTINGS:
                print(name + ": extensión no cargada; no aplica")
                continue
            if value is None:
                ready = False
                print(name + ": BLOQUEADO; ajuste requerido no disponible")
                continue
            allowed = connection.execute(
                "SELECT has_parameter_privilege(current_user, %s, 'SET')", (name,)
            ).fetchone()[0]
            print(name + (": coincide" if value == expected else ": requiere ajuste local")
                  + ("; permiso SET declarado" if allowed else "; permiso SET no declarado"))
            if name == "log_transaction_sample_rate" and value != "0":
                ready = False
                print("BLOQUEADO: muestreo previo activo")
    print("Diagnóstico de solo lectura terminado; no se probó la aplicación de ajustes.")
    return ready


def check_input():
    set_stage("prueba-entrada-local")
    if not sys.stdin.isatty():
        raise SetupBlocked()
    print("Utilizar solo texto ficticio de una línea. No se abre ninguna conexión.")
    first = read_hidden("Texto ficticio: ")
    second = read_hidden("Repetir texto ficticio: ")
    if not hmac.compare_digest(first.encode("utf-8"), second.encode("utf-8")):
        raise SetupBlocked()
    print("Entrada y repetición coinciden; contenido no mostrado.")


def main(diagnostic=False):
    set_stage("entrada-configuracion")
    if not sys.stdin.isatty():
        raise SetupBlocked()
    host = input("Host exacto del Session Pooler: ").strip()
    certificate = Path(input("Ruta del certificado CA: ").strip().strip('"')).expanduser().resolve()
    validate_destination(host, certificate)
    set_stage("confirmacion-proyecto")
    if input("Confirmar referencia del proyecto: ").strip() != PROJECT_REF:
        raise SetupBlocked()
    print("Entrada de una sola línea. Pegado: Ctrl+Shift+V o menú Pegar de la terminal.")
    print("Ctrl+C cancela. No pegar contraseñas en el prompt de PowerShell.")
    set_stage("entrada-administrativa")
    admin_password = read_hidden("Contraseña administrativa de postgres: ")
    try:
        set_stage("conexion")
        with psycopg.connect(
            host=host, port=5432, dbname="postgres",
            user=f"postgres.{PROJECT_REF}", password=admin_password,
            sslmode="verify-full", sslrootcert=str(certificate),
            connect_timeout=10, application_name="aquasmart-password-setup",
            autocommit=True, prepare_threshold=None,
        ) as connection:
            admin_password = None
            print("Conexión autenticada con TLS verificado.")
            if diagnostic:
                if not diagnose(connection):
                    raise SetupBlocked()
            else:
                change_password(connection)
    finally:
        admin_password = None
    if not diagnostic:
        print("Cambio confirmado. El rol permanece en NOLOGIN.")


def run(argv=None):
    parser = argparse.ArgumentParser(description="Preparación administrativa segura del rol lector.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--diagnose", action="store_true", help="Solo consultas de diagnóstico; no cambia la base.")
    mode.add_argument("--check-input", action="store_true", help="Prueba local con texto ficticio, sin conexión.")
    parser.add_argument("--show-asterisks", action="store_true", help="Asteriscos en consola Windows, incluido Python 3.13.")
    arguments = parser.parse_args(argv)
    global SHOW_ASTERISKS
    SHOW_ASTERISKS = arguments.show_asterisks
    set_stage("inicio")
    previous_logging_level = logging.root.manager.disable
    logging.disable(sys.maxsize)
    try:
        if arguments.check_input:
            check_input()
        elif arguments.diagnose:
            main(diagnostic=True)
        else:
            main()
        return 0
    except (Exception, KeyboardInterrupt) as error:
        # Driver exceptions can contain SQL/verifiers. Never print their contents.
        print_diagnostic(error)
        return 1
    finally:
        logging.disable(previous_logging_level)


if __name__ == "__main__":
    sys.exit(run())
