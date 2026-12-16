"""Retained independent SQLite scheduler and connection witnesses (D2-11/07)."""
from pathlib import Path
import sqlite3

import pytest

from infra.db.connection import get_connection


REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def sqlite_planes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """Replica los esquemas, pero nunca toca infra/db/*.db del checkout."""
    fsm_db = tmp_path / "fsm.db"
    queue_db = tmp_path / "queue.db"

    for db_path, schema in (
        (fsm_db, "infra/db/schema_fsm.sql"),
        (queue_db, "infra/db/schema_queue.sql"),
    ):
        conn = sqlite3.connect(db_path)
        try:
            conn.executescript((REPO_ROOT / schema).read_text(encoding="utf-8"))
            conn.commit()
        finally:
            conn.close()

    monkeypatch.setenv("FSM_DB_PATH", str(fsm_db))
    monkeypatch.setenv("QUEUE_DB_PATH", str(queue_db))
    return fsm_db, queue_db


def test_pppr_g3_effective_sqlite_wal_normal_busy_timeout(
    sqlite_planes: tuple[Path, Path],
) -> None:
    """F18-04 R3: measure actual connection PRAGMAs, not source-code text.

    Disposable queue file only; SQLite WAL+NORMAL is not a power-loss guarantee.
    """
    _, queue_db = sqlite_planes
    conn = get_connection(str(queue_db), timeout=7)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone() == ("wal",)
        assert conn.execute("PRAGMA synchronous").fetchone() == (1,)
        assert conn.execute("PRAGMA busy_timeout").fetchone() == (7000,)
    finally:
        conn.close()
