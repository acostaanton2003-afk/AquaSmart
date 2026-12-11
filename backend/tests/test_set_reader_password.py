"""Password setup guards with synthetic credentials and no network access."""
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace

import psycopg
import pytest

from tools import set_reader_password as setup

FAKE_PASSWORD = "FAKE-local-test-only-password-123456789"
FAKE_VERIFIER = b"SCRAM-SHA-256$FAKE-local-verifier"
FAKE_HOST = "aws-0-test.pooler.supabase.com"


class Result:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self):
        self.identity = ("postgres", "postgres", "postgres", "origin", "170006")
        self.marker = deepcopy(setup.EXPECTED_MARKER)
        self.owner = "postgres"
        self.role = [False] * 7 + [5, list(setup.EXPECTED_ROLE_SETTINGS), 0]
        self.settings = {name: "original" for name in setup.LOG_SETTINGS}
        self.settings["log_transaction_sample_rate"] = "0"
        self.initial_settings = dict(self.settings)
        self.calls = []
        self.sent = 0
        self.generated = 0
        self.committed = False
        self.rolled_back = False
        self.fail_setting = None
        self.mismatch_setting = None
        self.fail_sensitive = False
        self.change_login = False
        self.pgconn = SimpleNamespace(encrypt_password=self.encrypt_password)

    def encrypt_password(self, password, role, algorithm):
        assert password == FAKE_PASSWORD.encode()
        assert role == setup.READER_ROLE.encode()
        assert algorithm == b"scram-sha-256"
        self.generated += 1
        return FAKE_VERIFIER

    @contextmanager
    def transaction(self):
        before = dict(self.settings)
        try:
            yield
            self.committed = True
        except BaseException:
            self.rolled_back = True
            raise
        finally:
            self.settings = before

    def execute(self, query, params=None):
        if isinstance(query, psycopg.sql.Composable):
            self.sent += 1
            rendered = query.as_string()
            assert rendered.startswith('ALTER ROLE "aquasmart_dashboard_reader" PASSWORD ')
            assert "LOGIN" not in rendered
            assert FAKE_PASSWORD not in rendered
            assert FAKE_VERIFIER.decode() in rendered
            if self.fail_sensitive:
                raise psycopg.OperationalError(FAKE_VERIFIER.decode())
            if self.change_login:
                self.role[0] = True
            return Result(None)
        self.calls.append((query, params))
        if query == setup.IDENTITY_QUERY:
            return Result(self.identity)
        if query == setup.MARKER_QUERY:
            return Result((self.marker, self.owner))
        if query == setup.ROLE_QUERY:
            return Result(tuple(self.role) if self.role else None)
        if query == setup.READ_SETTING:
            value = self.settings.get(params[0])
            if params[0] == self.mismatch_setting:
                value = "unexpected"
            return Result((value,))
        if query == setup.SET_SETTING:
            name, value = params
            if name == self.fail_setting:
                raise psycopg.errors.InsufficientPrivilege("synthetic failure")
            self.settings[name] = value
            return Result((value,))
        assert query.startswith("SET LOCAL ")
        return Result(None)


@pytest.fixture(autouse=True)
def forbid_remote_connection(monkeypatch):
    def forbidden(**kwargs):
        pytest.fail("Network connections forbidden")
    monkeypatch.setattr(setup.psycopg, "connect", forbidden)


@pytest.fixture
def connection(monkeypatch):
    monkeypatch.setattr(setup, "read_hidden", lambda prompt: FAKE_PASSWORD)
    return FakeConnection()


def test_success_preserves_nologin_and_restores_local_settings(connection):
    setup.change_password(connection)
    assert connection.sent == connection.generated == 1
    assert connection.committed and not connection.rolled_back
    assert connection.role[0] is False
    assert connection.settings == connection.initial_settings


@pytest.mark.parametrize("name", setup.LOG_SETTINGS)
def test_each_setting_failure_prevents_secret_generation_and_send(connection, name):
    connection.fail_setting = name
    with pytest.raises(psycopg.Error):
        setup.change_password(connection)
    assert connection.sent == connection.generated == 0
    assert connection.rolled_back
    assert connection.settings == connection.initial_settings


@pytest.mark.parametrize("name", setup.LOG_SETTINGS)
def test_each_setting_readback_mismatch_blocks_send(connection, name):
    connection.mismatch_setting = name
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == connection.generated == 0


@pytest.mark.parametrize("name", setup.OPTIONAL_LOG_SETTINGS)
def test_optional_loaded_logging_is_protected(connection, name):
    connection.settings[name] = "enabled"
    setup.change_password(connection)
    assert (setup.SET_SETTING, (name, setup.OPTIONAL_LOG_SETTINGS[name])) in connection.calls
    assert connection.settings[name] == "enabled"


@pytest.mark.parametrize("key", setup.EXPECTED_MARKER)
def test_every_marker_field_is_required(connection, key):
    connection.marker.pop(key)
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == connection.generated == 0


@pytest.mark.parametrize("identity", [
    ("reader", "postgres", "postgres", "origin", "170006"),
    ("postgres", "reader", "postgres", "origin", "170006"),
    ("postgres", "postgres", "other", "origin", "170006"),
    ("postgres", "postgres", "postgres", "replica", "170006"),
    ("postgres", "postgres", "postgres", "origin", "180000"),
])
def test_identity_and_postgresql_17_guards(connection, identity):
    connection.identity = identity
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == 0


@pytest.mark.parametrize("index,value", [
    *[(index, True) for index in range(7)],
    (7, 10), (8, []), (9, 1),
])
def test_role_attributes_settings_and_memberships(connection, index, value):
    connection.role[index] = value
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == 0


def test_schema_owner_guard(connection):
    connection.owner = "other"
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == 0


@pytest.mark.parametrize("passwords", [
    ("short", "short"),
    (FAKE_PASSWORD, FAKE_PASSWORD + "different"),
    ("á" * 32, "á" * 32),
])
def test_password_validation(connection, monkeypatch, passwords):
    values = iter(passwords)
    monkeypatch.setattr(setup, "read_hidden", lambda prompt: next(values))
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == connection.generated == 0


def test_second_logging_check_blocks_late_change(connection):
    original = connection.pgconn.encrypt_password
    def tamper(*args):
        verifier = original(*args)
        connection.settings["log_statement"] = "all"
        return verifier
    connection.pgconn.encrypt_password = tamper
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == 0
    assert connection.generated == 1


def test_sensitive_error_rolls_back_without_output(connection, capsys):
    connection.fail_sensitive = True
    with pytest.raises(psycopg.Error):
        setup.change_password(connection)
    assert connection.rolled_back
    assert capsys.readouterr() == ("", "")


def test_postchange_nologin_guard_rolls_back(connection):
    connection.change_login = True
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.rolled_back


@pytest.mark.parametrize("host", [
    None, "aws-0-other.pooler.supabase.com",
    FAKE_HOST + ".evil.example", "127.0.0.1",
])
def test_endpoint_is_exactly_pinned(monkeypatch, tmp_path, host):
    monkeypatch.setattr(setup, "EXPECTED_POOLER_HOST", FAKE_HOST)
    certificate = tmp_path / "ca.crt"
    certificate.write_text("fake CA")
    with pytest.raises(setup.SetupBlocked):
        setup.validate_destination(host, certificate)


def test_unconfigured_pin_and_missing_ca_block(monkeypatch, tmp_path):
    monkeypatch.setattr(setup, "EXPECTED_POOLER_HOST", None)
    with pytest.raises(setup.SetupBlocked):
        setup.validate_destination(FAKE_HOST, tmp_path / "missing")
    monkeypatch.setattr(setup, "EXPECTED_POOLER_HOST", FAKE_HOST)
    with pytest.raises(setup.SetupBlocked):
        setup.validate_destination(FAKE_HOST, tmp_path / "missing")


def test_tls_and_administrative_pooler_identity(monkeypatch, tmp_path, connection):
    certificate = tmp_path / "ca.crt"
    certificate.write_text("fake CA")
    monkeypatch.setattr(setup, "EXPECTED_POOLER_HOST", FAKE_HOST)
    monkeypatch.setattr(setup.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    values = iter([FAKE_HOST, str(certificate), setup.PROJECT_REF])
    monkeypatch.setattr("builtins.input", lambda prompt: next(values))
    captured = {}
    @contextmanager
    def connect(**kwargs):
        captured.update(kwargs)
        yield connection
    monkeypatch.setattr(setup.psycopg, "connect", connect)
    setup.main()
    assert captured["sslmode"] == "verify-full"
    assert captured["sslrootcert"] == str(certificate)
    assert captured["user"] == f"postgres.{setup.PROJECT_REF}"
    assert captured["port"] == 5432
    assert captured["autocommit"] is True


@pytest.mark.parametrize("error", [RuntimeError(FAKE_PASSWORD), KeyboardInterrupt()])
def test_cli_sanitizes_errors_and_interrupts(monkeypatch, capsys, error):
    def fail():
        raise error
    monkeypatch.setattr(setup, "main", fail)
    assert setup.run() == 1
    output = capsys.readouterr()
    assert output.out.strip() == setup.FAILURE_MESSAGE
    assert output.err == ""


def test_getpass_fallback_does_not_accept_echo(monkeypatch):
    import warnings
    def fallback(prompt):
        warnings.warn("echo unavailable", setup.getpass.GetPassWarning)
        pytest.fail("Fallback must not read plaintext")
    monkeypatch.setattr(setup.getpass, "getpass", fallback)
    with pytest.raises(setup.getpass.GetPassWarning):
        setup.read_hidden("fake prompt")


def test_noninteractive_terminal_blocks_before_prompts(monkeypatch):
    monkeypatch.setattr(setup.sys, "stdin", SimpleNamespace(isatty=lambda: False))
    with pytest.raises(setup.SetupBlocked):
        setup.main()


def test_preexisting_transaction_sampling_blocks_before_begin(connection):
    connection.settings["log_transaction_sample_rate"] = "0.5"
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert not connection.committed and not connection.rolled_back
    assert connection.sent == connection.generated == 0


def test_invalid_verifier_never_sent(connection):
    connection.pgconn.encrypt_password = lambda *args: b"md5-fake"
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == 0


def test_missing_role_blocks(connection):
    connection.role = None
    with pytest.raises(setup.SetupBlocked):
        setup.change_password(connection)
    assert connection.sent == 0


def test_project_confirmation_blocks_connection(monkeypatch, tmp_path):
    certificate = tmp_path / "ca.crt"
    certificate.write_text("fake CA")
    monkeypatch.setattr(setup, "EXPECTED_POOLER_HOST", FAKE_HOST)
    monkeypatch.setattr(setup.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    values = iter([FAKE_HOST, str(certificate), "wrong-project"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(values))
    with pytest.raises(setup.SetupBlocked):
        setup.main()


@pytest.mark.parametrize("name", setup.OPTIONAL_LOG_SETTINGS)
def test_loaded_optional_logging_failure_blocks_send(connection, name):
    connection.settings[name] = "enabled"
    connection.fail_setting = name
    with pytest.raises(psycopg.Error):
        setup.change_password(connection)
    assert connection.sent == connection.generated == 0
    assert connection.rolled_back


def test_cli_sanitizes_sensitive_statement_failure(connection, monkeypatch, capsys):
    connection.fail_sensitive = True
    monkeypatch.setattr(setup, "main", lambda: setup.change_password(connection))
    assert setup.run() == 1
    output = capsys.readouterr()
    assert output.out.strip() == setup.FAILURE_MESSAGE
    assert output.err == ""
    assert FAKE_VERIFIER.decode() not in output.out
    assert connection.rolled_back


def test_relative_certificate_rejected(monkeypatch):
    from pathlib import Path
    monkeypatch.setattr(setup, "EXPECTED_POOLER_HOST", FAKE_HOST)
    with pytest.raises(setup.SetupBlocked):
        setup.validate_destination(FAKE_HOST, Path("relative-ca.crt"))
