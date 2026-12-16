"""G3-B4/3b: integration with real disposable SQLite DBs, no network/Groq/PDF.

Retained independent repository scheduler and recovery selectors.
"""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.ast.enums import ContentNodeType, TranslationStrategy
from core.ast.models import ASTNode, MathPayload, ParagraphPayload, TranslationTaskType
from core.ast.grouper import SemanticGroup
from core.chunking.manifest_contract import ChunkPlan
from core.chunking.contextual_plan import prepare_contextual_plan
from infra.db.context_snapshot_repo import DurableContextPlanRepository
from infra.db.control_repo import ControlPlaneRepository
from infra.db.staged_publication import publish_staged_plan, finalize_published_plan

ROOT = Path(__file__).resolve().parents[2]


class _Estimator:
    def estimate_tokens(self, text):
        return len(text.split())


def _plan():
    ast = [
        ASTNode(node_id="eq", sequence_id=1, node_type=ContentNodeType.DISPLAY_EQUATION,
                strategy=TranslationStrategy.PASSTHROUGH,
                payload=MathPayload(content="E=mc^2")),
        ASTNode(node_id="a", sequence_id=2, node_type=ContentNodeType.PARAGRAPH,
                payload=ParagraphPayload(content="Alpha.")),
        ASTNode(node_id="b", sequence_id=3, node_type=ContentNodeType.PARAGRAPH,
                payload=ParagraphPayload(content=" Beta.")),
    ]
    prepared = prepare_contextual_plan(
        document_id="doc_b43b", raw_ast=ast, estimator=_Estimator(),
    )
    return list(prepared.ast), prepared.plan


def _source_result(plan, unit):
    return json.dumps({
        "schema_version": 1, "document_id": plan.document_id,
        "ast_hash": plan.ast_hash, "manifest_sha256": plan.digest,
        "chunk_id": unit.chunk_id,
        "members": [{
            "node_id": m.node_id, "segment_index": m.segment_index,
            "source_sha256": sha256(m.source_text.encode("utf8")).hexdigest(),
            "translated_text": f"Traduccion-{index}",
        } for index, m in enumerate(unit.members)],
    }, ensure_ascii=False)


def _create_fsm(conn, plan):
    conn.execute("""CREATE TABLE document_fsm (
        document_id TEXT NOT NULL, ast_hash TEXT NOT NULL,
        current_state TEXT NOT NULL, state_version INTEGER NOT NULL,
        is_terminal INTEGER NOT NULL DEFAULT 0, entered_state_at REAL NOT NULL,
        updated_at REAL NOT NULL, failure_reason TEXT,
        suspended_state TEXT, PRIMARY KEY(document_id, ast_hash)
    )""")
    conn.execute(
        "INSERT INTO document_fsm "
        "(document_id, ast_hash, current_state, state_version, entered_state_at, updated_at) "
        "VALUES (?,?, 'PROCESSING', 1, 1.0, 1.0)",
        (plan.document_id, plan.ast_hash),
    )
    conn.commit()


@pytest.fixture
def dbs(tmp_path):
    ast, plan = _plan()
    qc = sqlite3.connect(tmp_path / "queue.db")
    mc = sqlite3.connect(tmp_path / "materialized.db")
    fc = sqlite3.connect(tmp_path / "fsm.db")
    qc.executescript((ROOT / "infra/db/schema_queue.sql").read_text(encoding="utf8"))
    mc.executescript((ROOT / "infra/db/schema_materialized.sql").read_text(encoding="utf8"))
    _create_fsm(fc, plan)
    repo = ControlPlaneRepository(qc)
    DurableContextPlanRepository(repo).enqueue_verified(plan, ast)
    data = SimpleNamespace(ast=ast, plan=plan, q=qc, m=mc, f=fc,
                           repo=repo, root=tmp_path)
    try:
        yield data
    finally:
        fc.close()
        mc.close()
        qc.close()


def _stage(d):
    for _ in d.plan.units:
        lease = d.repo.pick_task("worker", d.plan.document_id, d.plan.ast_hash)
        assert lease is not None
        unit = next(u for u in d.plan.units if u.chunk_id == lease.node_id)
        response = None if unit.chunk_type == TranslationTaskType.PRESERVE else _source_result(d.plan, unit)
        d.repo.stage_chunk_result(d.plan, d.ast, chunk_id=unit.chunk_id,
                                  task_id=lease.task_id, worker_id="worker",
                                  execution_id=lease.execution_id, raw_response=response)


def _fsm_state(d):
    return d.f.execute(
        "SELECT current_state FROM document_fsm WHERE document_id=? AND ast_hash=?",
        (d.plan.document_id, d.plan.ast_hash),
    ).fetchone()[0]


def _states(d):
    return {row[0] for row in d.q.execute("SELECT task_state FROM chunk_tasks WHERE worker_type='LLM'")}


@pytest.mark.parametrize("state", ["RESULT_STAGED", "COMPLETED"])
def test_g3_recovery_selector_handles_both_homogeneous_states(dbs, monkeypatch, state):
    _stage(dbs)
    if state == "COMPLETED":
        publish_staged_plan(dbs.repo, dbs.m, dbs.plan, dbs.ast)
        finalize_published_plan(dbs.repo, dbs.m, dbs.plan, dbs.ast)
    dbs.q.execute("ATTACH DATABASE ? AS fsm_db", (str(dbs.root / "fsm.db"),))
    dbs.q.commit()
    monkeypatch.setattr("infra.db.control_repo.ensure_fsm_database_attached", lambda conn: None)
    assert dbs.repo.find_documents_ready_for_g3_recovery() == [(dbs.plan.document_id, dbs.plan.ast_hash)]
    if state == "RESULT_STAGED":
        assert dbs.repo.find_documents_with_pending_chunks() == []


def test_g3_recovery_selector_excludes_incomplete_and_finished_fsm(dbs, monkeypatch):
    dbs.q.execute("ATTACH DATABASE ? AS fsm_db", (str(dbs.root / "fsm.db"),))
    dbs.q.commit()
    monkeypatch.setattr("infra.db.control_repo.ensure_fsm_database_attached", lambda conn: None)
    assert dbs.repo.find_documents_ready_for_g3_recovery() == []
    _stage(dbs)
    dbs.f.execute("UPDATE document_fsm SET current_state='READY_FOR_ASSEMBLY'")
    dbs.f.commit()
    assert dbs.repo.find_documents_ready_for_g3_recovery() == []


def test_failed_plus_staged_plan_is_selected_for_fatal_handling(dbs, monkeypatch):
    _stage(dbs)
    dbs.q.execute("UPDATE chunk_tasks SET task_state='FAILED' WHERE node_id=?",
                  (dbs.plan.units[0].chunk_id,))
    dbs.q.commit()
    dbs.q.execute("ATTACH DATABASE ? AS fsm_db", (str(dbs.root / "fsm.db"),))
    dbs.q.commit()
    monkeypatch.setattr("infra.db.control_repo.ensure_fsm_database_attached", lambda conn: None)
    assert dbs.repo.find_documents_ready_for_g3_recovery() == [(dbs.plan.document_id, dbs.plan.ast_hash)]


def test_g3_recovery_selector_rejects_invalid_limit(dbs):
    with pytest.raises(ValueError, match="G3_B4_3B_INVALID_SAMPLE_SIZE"):
        dbs.repo.find_documents_ready_for_g3_recovery(0)


@pytest.mark.parametrize("other_state", [
    "G3_EXTERNAL_UNKNOWN", "PENDING", "COMPLETED", "RESULT_STAGED",
])
def test_g3_scheduler_excludes_unknown_generation(dbs, monkeypatch, other_state):
    """Unknown external effect poisons the generation, even with runnable work.

    Both selectors must be safe for a long-running daemon. A direct pick_task()
    check is not enough: the scheduler itself must not choose the generation.
    """
    monkeypatch.setenv("FSM_DB_PATH", str(dbs.root / "fsm.db"))
    rows = dbs.q.execute(
        "SELECT task_id FROM chunk_tasks WHERE worker_type='LLM' ORDER BY task_id"
    ).fetchall()
    assert len(rows) == 2
    dbs.q.execute(
        "UPDATE chunk_tasks SET task_state='G3_EXTERNAL_UNKNOWN' WHERE task_id=?",
        (rows[0][0],),
    )
    dbs.q.execute(
        "UPDATE chunk_tasks SET task_state=? WHERE task_id=?",
        (other_state, rows[1][0]),
    )
    dbs.q.commit()

    before = dbs.q.execute(
        "SELECT task_id,task_state,execution_id,lease_owner FROM chunk_tasks "
        "WHERE worker_type='LLM' ORDER BY task_id"
    ).fetchall()
    assert dbs.repo.find_documents_with_pending_chunks() == []
    assert dbs.repo.find_documents_ready_for_g3_recovery() == []
    assert dbs.q.execute(
        "SELECT task_id,task_state,execution_id,lease_owner FROM chunk_tasks "
        "WHERE worker_type='LLM' ORDER BY task_id"
    ).fetchall() == before
    assert _fsm_state(dbs) == "PROCESSING"


def test_g3_scheduler_keeps_valid_pending_and_completed_generations(dbs, monkeypatch):
    """Guard cannot hide runnable plans or durable completion recovery."""
    monkeypatch.setenv("FSM_DB_PATH", str(dbs.root / "fsm.db"))
    generation = [(dbs.plan.document_id, dbs.plan.ast_hash)]
    assert dbs.repo.find_documents_with_pending_chunks() == generation
    assert dbs.repo.find_documents_ready_for_g3_recovery() == []

    dbs.q.execute(
        "UPDATE chunk_tasks SET task_state='COMPLETED' WHERE worker_type='LLM'"
    )
    dbs.q.commit()
    assert dbs.repo.find_documents_with_pending_chunks() == generation
    assert dbs.repo.find_documents_ready_for_g3_recovery() == generation
