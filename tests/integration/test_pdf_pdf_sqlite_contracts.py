"""Retained independent SQLite scheduler and connection witnesses (D2-11/07)."""
from pathlib import Path
import sqlite3

import pytest

from infra.db.connection import get_connection
from infra.db.control_repo import ControlPlaneRepository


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


def test_scheduler_reuses_attached_fsm_database(sqlite_planes: tuple[Path, Path]) -> None:
    """Una conexion queue con fsm_db preadjunta debe poder consultar el scheduler."""
    fsm_db, queue_db = sqlite_planes

    # Seed the historical scheduler's input directly; no FSM writer is needed.
    with sqlite3.connect(fsm_db) as fsm_conn:
        fsm_conn.execute(
            "INSERT INTO document_fsm (document_id, ast_hash, current_state, state_version, updated_at) "
            "VALUES (?, ?, 'PROCESSING', 2, 1.0)",
            ("d2_11_contract_doc", "d2_11_contract_ast"),
        )

    queue_conn = get_connection(str(queue_db), timeout=5)
    try:
        repository = ControlPlaneRepository(queue_conn)
        repository.enqueue_tasks("d2_11_contract_doc", "d2_11_contract_ast", ["chunk_a"])
        attached_names = {row[1] for row in queue_conn.execute("PRAGMA database_list")}
        assert "fsm_db" in attached_names, "Precondicion fallida: get_connection no adjunto FSM"

        # En a308ca7 este metodo intenta ATTACH fsm_db por segunda vez.
        result = repository.find_documents_with_pending_chunks(sample_size=10)
        assert ("d2_11_contract_doc", "d2_11_contract_ast") in result
    finally:
        queue_conn.close()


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
