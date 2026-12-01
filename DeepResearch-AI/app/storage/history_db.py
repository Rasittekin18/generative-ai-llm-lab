import asyncio
import json
import sqlite3
from pathlib import Path
from typing import Any

from app.schemas.research import ComparisonReport


class HistoryRepository:
    """Async-friendly SQLite repository for storing and retrieving ComparisonReports."""

    def __init__(self, db_path: str = "data/history.db") -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sync(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS research_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    winner TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    async def init_db(self) -> None:
        """Create the research_history table if it does not exist."""
        await asyncio.to_thread(self._init_sync)

    async def save_report(self, report: ComparisonReport) -> int:
        """Persist a ComparisonReport and return its database ID."""
        def _save() -> int:
            self._init_sync()
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO research_history (query, winner, report_json)
                    VALUES (?, ?, ?)
                    """,
                    (report.query, report.winner_recommendation, report.model_dump_json()),
                )
                conn.commit()
                return int(cursor.lastrowid or 0)

        return await asyncio.to_thread(_save)

    async def list_recent(self, limit: int = 10) -> list[dict[str, Any]]:
        """Return recent research summaries."""
        def _list() -> list[dict[str, Any]]:
            self._init_sync()
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT id, query, winner, created_at
                    FROM research_history
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
                return [dict(row) for row in rows]

        return await asyncio.to_thread(_list)

    async def get_by_id(self, report_id: int) -> dict[str, Any] | None:
        """Retrieve a full report by ID."""
        def _get() -> dict[str, Any] | None:
            self._init_sync()
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT id, query, winner, report_json, created_at FROM research_history WHERE id = ?",
                    (report_id,),
                ).fetchone()
                if not row:
                    return None
                return {
                    "id": row["id"],
                    "query": row["query"],
                    "winner": row["winner"],
                    "created_at": row["created_at"],
                    "report": json.loads(row["report_json"]),
                }

        return await asyncio.to_thread(_get)
