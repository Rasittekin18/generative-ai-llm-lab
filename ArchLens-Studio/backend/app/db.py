"""SQLite persistence for scan history."""

import json
import sqlite3
from pathlib import Path
from app.models import ScanResult, ScanSummary

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "db" / "archlens.db"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DEFAULT_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scans (
                scan_id TEXT PRIMARY KEY,
                project_name TEXT NOT NULL,
                root_path TEXT NOT NULL,
                scanned_at TEXT NOT NULL,
                total_files INTEGER NOT NULL,
                total_loc INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_scan(result: ScanResult, db_path: Path | None = None) -> None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO scans
            (scan_id, project_name, root_path, scanned_at, total_files, total_loc, payload_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.scan_id,
                result.project_name,
                result.root_path,
                result.scanned_at,
                result.metrics.total_files,
                result.metrics.total_loc,
                result.model_dump_json(),
            ),
        )
        conn.commit()


def list_scans(limit: int = 15, db_path: Path | None = None) -> list[ScanSummary]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT scan_id, project_name, root_path, scanned_at, total_files, total_loc
            FROM scans
            ORDER BY scanned_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [ScanSummary(**dict(r)) for r in rows]


def get_scan(scan_id: str, db_path: Path | None = None) -> ScanResult | None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT payload_json FROM scans WHERE scan_id = ?", (scan_id,)
        ).fetchone()
    if not row:
        return None
    return ScanResult.model_validate(json.loads(row["payload_json"]))
