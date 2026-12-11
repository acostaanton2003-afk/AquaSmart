"""SQLite persistence for local reports only; telemetry and seed rows are never inserted."""
from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3
from uuid import UUID

from app.schemas import Incident, IncidentEvent


class StorageUnavailable(RuntimeError):
    def __init__(self):
        super().__init__("Almacenamiento local no disponible. No se confirmó el cambio. Conserva la base y revisa permisos, espacio y registros; no la borres ni reintentes automáticamente.")


class StorageConflict(RuntimeError):
    pass


def default_database_path():
    default = Path(__file__).resolve().parents[2] / ".aquasmart"
    return Path(os.environ.get("AQUASMART_LOCAL_DATA_DIR", default)).resolve() / "incidents.sqlite3"


class IncidentStorage:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else default_database_path()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            raise StorageUnavailable() from None
        with self.connection(create=True) as db:
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise StorageUnavailable()
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise StorageUnavailable()
            if version == 0:
                if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone():
                    raise StorageUnavailable()
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE reports (id TEXT PRIMARY KEY, payload TEXT NOT NULL, photo BLOB CHECK(photo IS NULL OR length(photo)<=1048576))")
                db.execute("CREATE TABLE events (incident_id TEXT NOT NULL, sequence INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('open','in_progress','resolved')), created_at TEXT NOT NULL, PRIMARY KEY(incident_id, sequence))")
                db.execute("PRAGMA user_version=1")

    @contextmanager
    def connection(self, create=False):
        try:
            # After initialization, a missing file must fail, never recreate an empty store.
            target = str(self.path) if create else self.path.resolve().as_uri() + "?mode=rw"
            with closing(sqlite3.connect(target, uri=not create, timeout=2)) as db:
                db.execute("PRAGMA synchronous=FULL")
                with db:
                    yield db
        except (sqlite3.Error, OSError):
            raise StorageUnavailable() from None

    def load(self):
        reports, photos, changes = {}, {}, {}
        try:
            with self.connection() as db:
                db.execute("BEGIN")
                for identifier, payload, photo in db.execute("SELECT id,payload,photo FROM reports"):
                    report = Incident.model_validate_json(payload).model_dump()
                    if str(report["id"]) != identifier or report["source"] != "local_report":
                        raise StorageUnavailable()
                    reports[report["id"]] = report
                    if photo is not None:
                        photos[report["id"]] = bytes(photo)
                for identifier, status, created_at in db.execute("SELECT incident_id,status,created_at FROM events ORDER BY incident_id,sequence"):
                    event = IncidentEvent.model_validate({"status": status, "created_at": created_at}).model_dump()
                    changes.setdefault(UUID(identifier), []).append(event)
            if len(reports) > 20 or any(identifier not in changes for identifier in reports):
                raise StorageUnavailable()
            return reports, photos, changes
        except (ValueError, TypeError, KeyError):
            raise StorageUnavailable() from None

    def create(self, report, photo, event, limit):
        payload = Incident.model_validate(report).model_dump_json()
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT count(*) FROM reports").fetchone()[0] >= limit:
                raise StorageConflict("Se alcanzó el límite de reportes persistentes.")
            db.execute("INSERT INTO reports(id,payload,photo) VALUES(?,?,?)", (str(report["id"]), payload, photo))
            db.execute("INSERT INTO events(incident_id,sequence,status,created_at) VALUES(?,?,?,?)",
                       (str(report["id"]), 1, event["status"], event["created_at"].isoformat()))

    def append_event(self, identifier, event, expected_status):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            latest = db.execute("SELECT sequence,status FROM events WHERE incident_id=? ORDER BY sequence DESC LIMIT 1", (str(identifier),)).fetchone()
            if latest and latest[1] != expected_status:
                raise StorageConflict("El estado persistente cambió; reinicia la instancia para recargarlo antes de reintentar.")
            sequence = latest[0] + 1 if latest else 1
            db.execute("INSERT INTO events(incident_id,sequence,status,created_at) VALUES(?,?,?,?)",
                       (str(identifier), sequence, event["status"], event["created_at"].isoformat()))
