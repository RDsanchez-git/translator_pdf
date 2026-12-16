import tempfile
import sqlite3
import sys
import unittest
import time
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(BASE_DIR))

from infra.db.connection import get_connection  # noqa: E402
from infra.db.fsm_repository import FSMRepository  # noqa: E402
from runtime.recovery import AbandonedProcessWatchdog  # noqa: E402
from runtime.resumer import OnDemandResumeManager  # noqa: E402

class TestRecoveryAndResumeEndToEnd(unittest.TestCase):
    """Historical watchdog/resumer lifecycle and connection ownership only."""

    @classmethod
    def setUpClass(cls):
        # Unittest runs class cleanups even if setUpClass later raises.
        scratch = tempfile.TemporaryDirectory(prefix="tst-stab-recovery-")
        cls.addClassCleanup(scratch.cleanup)
        cls.test_db = str(Path(scratch.name) / "test_fsm.db")

        conn = get_connection(cls.test_db)
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS document_fsm (
                    document_id TEXT, ast_hash TEXT, current_state TEXT,
                    state_version INTEGER DEFAULT 1, is_terminal INTEGER DEFAULT 0,
                    suspended_state TEXT, failure_reason TEXT, entered_state_at REAL,
                    created_at REAL, updated_at REAL, PRIMARY KEY (document_id, ast_hash)
                );
            """)
            conn.commit()
        finally:
            conn.close()

    def test_complete_crash_recovery_and_resume_lifecycle(self):
        doc_id = "doc_test_resilience_11c"
        ast_hash = "7a40b904c0ec401b"
        
        conn = get_connection(self.test_db)
        try:
            fsm_repo = FSMRepository(conn)
            fsm_repo.initialize_document(doc_id, ast_hash)
            past_time = time.time() - 5000
            conn.execute("UPDATE document_fsm SET current_state = 'PROCESSING', updated_at = ? WHERE document_id = ?", (past_time, doc_id))
            conn.commit()
            status_before = fsm_repo.get_status(doc_id, ast_hash)
            assert status_before is not None
            self.assertEqual(status_before.current_state, "PROCESSING")
        finally:
            conn.close()

        service_connections = []

        def record_service_connection(db_path: str, timeout: int = 15):
            conn = get_connection(db_path, timeout=timeout)
            service_connections.append(conn)
            return conn

        watchdog = AbandonedProcessWatchdog(fsm_db_path=self.test_db)
        with patch("runtime.recovery.get_connection", side_effect=record_service_connection):
            watchdog.execute_sweep(threshold_sec=3600)
        self.assertEqual(len(service_connections), 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            service_connections[-1].execute("SELECT 1")
        
        conn = get_connection(self.test_db)
        try:
            fsm_repo = FSMRepository(conn)
            status_after_watchdog = fsm_repo.get_status(doc_id, ast_hash)
            assert status_after_watchdog is not None
            self.assertEqual(status_after_watchdog.current_state, "STALLED")
            self.assertEqual(status_after_watchdog.suspended_state, "PROCESSING")
        finally:
            conn.close()

        resumer = OnDemandResumeManager(fsm_db_path=self.test_db)
        with patch("runtime.resumer.get_connection", side_effect=record_service_connection):
            self.assertTrue(resumer.rescue_stalled_document(doc_id, ast_hash))
        self.assertEqual(len(service_connections), 2)
        with self.assertRaises(sqlite3.ProgrammingError):
            service_connections[-1].execute("SELECT 1")
        
        conn = get_connection(self.test_db)
        try:
            fsm_repo = FSMRepository(conn)
            status_after_resume = fsm_repo.get_status(doc_id, ast_hash)
            assert status_after_resume is not None
            self.assertEqual(status_after_resume.current_state, "PROCESSING")
        finally:
            conn.close()

if __name__ == "__main__":
    unittest.main()