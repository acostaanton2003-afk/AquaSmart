"""Evaluate the existing, trusted demo seed in memory; never contact PostgreSQL.

This narrow SQLite adapter supports our seed, not arbitrary PostgreSQL migrations.
Only the two incident projection triggers needed by the fixtures are reproduced.
"""
from contextlib import closing
from datetime import datetime, timedelta
from functools import lru_cache
import json
from pathlib import Path
import re
import sqlite3
from uuid import UUID

SEED_PATH = Path(__file__).resolve().parents[2] / "database/seeds/001_demo_data.sql"
EXPECTED_COUNTS = dict(zip(
    ("residentials", "sectors", "tanks", "sensors", "sensor_readings", "incidents", "incident_events", "alerts"),
    (1, 3, 3, 9, 48, 3, 6, 3),
))


def sqlite_seed(source):
    """Translate only the expressions used by the versioned synthetic seed."""
    source = re.sub(r"--[^\n]*", "", source)
    source = re.sub(r"::(?:uuid|text|timestamptz)\b", "", source)
    source = re.sub(r"\(ARRAY\[([\d,]+)\]\)\[sample \+ 1\]",
                    r"array_item('\1', sample + 1)", source)
    source = re.sub(r"'([^']+)' \+ sample \* interval '(\d+) seconds'",
                    r"add_seconds('\1', sample * \2)", source)
    source = re.sub(
        r"generate_series\((\d+), (\d+)\) AS (\w+)",
        lambda match: f"(SELECT value AS {match[3]} FROM demo_numbers "
                      f"WHERE value BETWEEN {match[1]} AND {match[2]})",
        source,
    )
    source = source.replace("INSERT INTO", "INSERT OR IGNORE INTO")
    return re.sub(r"ON CONFLICT \(id\) DO NOTHING", "", source)


def create_fixture_tables(connection, source):
    """Column lists come from the seed; no duplicated fixture records."""
    definitions = re.findall(r"INSERT INTO aquasmart\.(\w+)\s*\(([^)]+)\)", source)
    columns_by_table = {}
    for table, columns in definitions:
        if table not in EXPECTED_COUNTS:
            raise ValueError("Unexpected demo table")
        columns_by_table[table] = [column.strip() for column in columns.split(",")]
    if set(columns_by_table) != set(EXPECTED_COUNTS):
        raise ValueError("Incomplete demo seed")
    extras = {
        "incidents": ["status TEXT DEFAULT 'open'"],
        "alerts": ["source TEXT DEFAULT 'simulated'", "closed_at TEXT"],
    }
    for table, columns in columns_by_table.items():
        if not all(re.fullmatch(r"[a-z_][a-z0-9_]*", column) for column in columns):
            raise ValueError("Unexpected demo column")
        declarations = ["id TEXT PRIMARY KEY" if column == "id" else column for column in columns]
        declarations.extend(extras.get(table, []))
        connection.execute(f"CREATE TABLE aquasmart.{table} ({', '.join(declarations)})")
    connection.executescript("""
        CREATE TRIGGER aquasmart.demo_initial_event AFTER INSERT ON incidents BEGIN
          INSERT INTO incident_events
            (id, incident_id, actor_id, sequence_number, from_status, to_status, created_at)
          VALUES (NEW.id, NEW.id, NEW.reporter_id, 1, NULL, 'open', NEW.created_at);
        END;
        CREATE TRIGGER aquasmart.demo_incident_status AFTER INSERT ON incident_events BEGIN
          UPDATE incidents SET status = NEW.to_status,
            updated_at = max(updated_at, NEW.created_at) WHERE id = NEW.incident_id;
        END;
    """)


def typed_row(row):
    result = dict(row)
    for key, value in result.items():
        if value is None:
            continue
        if key == "id" or key.endswith("_id"):
            result[key] = UUID(value)
        elif key.endswith("_at"):
            result[key] = datetime.fromisoformat(value.replace("Z", "+00:00"))
        elif key in ("latitude", "longitude"):
            result[key] = round(value, 6)
        elif key == "evidence":
            result[key] = json.loads(value)
    return result


@lru_cache(maxsize=1)
def load_demo_seed():
    source = SEED_PATH.read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("ATTACH DATABASE ':memory:' AS aquasmart")
        connection.execute("CREATE TABLE demo_numbers (value INTEGER)")
        connection.executemany("INSERT INTO demo_numbers VALUES (?)", [(number,) for number in range(6)])
        connection.create_function("lpad", 3, lambda value, width, fill: str(value).rjust(width, fill))
        connection.create_function("array_item", 2, lambda values, index: json.loads("[" + values + "]")[index - 1])
        connection.create_function("add_seconds", 2, lambda value, seconds:
            (datetime.fromisoformat(value.replace("Z", "+00:00")) + timedelta(seconds=seconds)).isoformat())
        create_fixture_tables(connection, source)
        connection.executescript(sqlite_seed(source))
        data = {table: [typed_row(row) for row in connection.execute(f"SELECT * FROM aquasmart.{table}")]
                for table in EXPECTED_COUNTS}
    if {table: len(rows) for table, rows in data.items()} != EXPECTED_COUNTS:
        raise ValueError("Unexpected demo counts")
    return data
