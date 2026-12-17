"""Conexiones SQLite aisladas para los consumidores aún activos."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from infra.db.connection import get_connection


def test_pppr_g3_effective_sqlite_wal_normal_busy_timeout(tmp_path: Path) -> None:
    """Measure connection settings on a disposable database used like the quota store."""
    with closing(get_connection(str(tmp_path / "quota.db"), timeout=7)) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone() == ("wal",)
        assert conn.execute("PRAGMA synchronous").fetchone() == (1,)
        assert conn.execute("PRAGMA busy_timeout").fetchone() == (7000,)


@pytest.mark.parametrize("existing", [True, False], ids=["present", "absent"])
def test_connection_does_not_attach_legacy_fsm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, existing: bool,
) -> None:
    """Even a reused queue filename must never open or create a second database."""
    fsm = tmp_path / "fsm.db"
    queue = tmp_path / "queue.db"
    monkeypatch.setenv("FSM_DB_PATH", str(fsm))
    monkeypatch.setenv("QUEUE_DB_PATH", str(queue))
    if existing:
        with closing(sqlite3.connect(fsm)) as other:
            other.execute("CREATE TABLE marker (id INTEGER)")
    before = fsm.read_bytes() if existing else None

    with closing(get_connection(str(queue))) as conn:
        databases = conn.execute("PRAGMA database_list").fetchall()
        assert [(name, Path(path)) for _, name, path in databases] == [("main", queue.resolve())]
    if existing:
        assert fsm.read_bytes() == before
    else:
        assert not fsm.exists()
