import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import (
    DB_PATH,
    DEFAULT_GEO_ENABLED,
    DEFAULT_GEO_MAX_RADIUS_M,
    DEFAULT_GEO_SAME_RADIUS_M,
    DEFAULT_PRIORITY_BANDS,
    DEFAULT_PRIORITY_WEIGHTS,
)

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=20.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 10000;")
    # DELETE journal mode avoids OneDrive sync-locks on -wal/-shm sidecar files on Windows.
    conn.execute("PRAGMA journal_mode = DELETE;")
    return conn


@contextmanager
def db_session(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_session(db_path) as conn:
        conn.executescript(schema_sql)
        existing = conn.execute("SELECT id FROM priority_configs WHERE id = 1").fetchone()
        if not existing:
            conn.execute(
                """
                INSERT INTO priority_configs (
                    id, frequency_weight, urgency_weight, geographic_impact_weight,
                    critical_min, high_min, medium_min,
                    geo_enabled, geo_same_radius_m, geo_max_radius_m, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    1,
                    DEFAULT_PRIORITY_WEIGHTS["frequency"],
                    DEFAULT_PRIORITY_WEIGHTS["urgency"],
                    DEFAULT_PRIORITY_WEIGHTS["geographic_impact"],
                    DEFAULT_PRIORITY_BANDS["critical_min"],
                    DEFAULT_PRIORITY_BANDS["high_min"],
                    DEFAULT_PRIORITY_BANDS["medium_min"],
                    1 if DEFAULT_GEO_ENABLED else 0,
                    DEFAULT_GEO_SAME_RADIUS_M,
                    DEFAULT_GEO_MAX_RADIUS_M,
                    utc_now_iso(),
                ),
            )


def get_active_dataset_id(conn: sqlite3.Connection) -> int | None:
    row = conn.execute(
        "SELECT id FROM datasets WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if row:
        return int(row["id"])
    row = conn.execute("SELECT id FROM datasets ORDER BY id DESC LIMIT 1").fetchone()
    return int(row["id"]) if row else None
