"""Retained pure generation-bound context verification after G3 persistence retirement."""
from dataclasses import replace

import pytest

from core.ast.enums import ContentNodeType
from core.ast.hashing import compute_ast_hash
from core.ast.models import ASTNode, ParagraphPayload
from core.ast.grouper import SemanticGroup
from core.chunking.manifest_contract import ChunkPlan
from core.chunking.semantic_chunking import ChunkPolicy, TokenBudgetChunker
from core.context.plan_context_contract import derive_verified_plan_contexts
from core.normalization.enrichers.context_enricher import HierarchicalContextEnricher



class _Estimator:
    def estimate_tokens(self, text: str) -> int:
        return max(1, len(text.split()))


def _fixture():
    ast = [
        ASTNode(node_id="node_a", sequence_id=1, node_type=ContentNodeType.PARAGRAPH,
                payload=ParagraphPayload(content="Alpha.")),
        ASTNode(node_id="node_b", sequence_id=2, node_type=ContentNodeType.PARAGRAPH,
                payload=ParagraphPayload(content=" Beta.")),
    ]
    enriched, registry, _, _ = HierarchicalContextEnricher().enrich_document(ast)
    assert registry["schema_version"] == "1.0.1"
    context_id = enriched[0].control_plane["context_id"]
    assert enriched[1].control_plane["context_id"] == context_id
    units = TokenBudgetChunker(
        _Estimator(), ChunkPolicy(max_tokens=80, prompt_overhead_tokens=0),
    ).chunk_group(
        SemanticGroup(structural_path=("root",), context_id=context_id, nodes=ast),
        1,
    )
    plan = ChunkPlan.build("doc_w08", compute_ast_hash(ast), ast, units)
    return ast, plan, context_id


def test_w08_inference_plan_with_global_root_is_rejected():
    ast, plan, _ = _fixture()
    mutated_unit = replace(plan.units[0], context_id="GLOBAL_ROOT")
    wrong = ChunkPlan.build(plan.document_id, plan.ast_hash, ast, [mutated_unit])
    with pytest.raises(ValueError, match="W08_CONTEXT_PLAN_ID_MISMATCH"):
        derive_verified_plan_contexts(wrong, ast)


def test_w08_plan_context_depth_mismatch_is_rejected():
    ast, plan, _ = _fixture()
    wrong_unit = replace(plan.units[0], context_depth=0)
    wrong = ChunkPlan.build(plan.document_id, plan.ast_hash, ast, [wrong_unit])
    with pytest.raises(ValueError, match="W08_CONTEXT_PLAN_DEPTH_MISMATCH"):
        derive_verified_plan_contexts(wrong, ast)


def test_w08_ast_generation_mismatch_rejected():
    ast, plan, _ = _fixture()
    alternate = [
        ast[0].model_copy(update={"payload": ParagraphPayload(content="Other source.")}),
        ast[1],
    ]
    with pytest.raises(ValueError, match="W08_CONTEXT_AST_GENERATION_MISMATCH"):
        derive_verified_plan_contexts(plan, alternate)


def test_w08_derived_snapshots_never_claim_a_provider_authority():
    ast, plan, context_id = _fixture()
    snapshots = derive_verified_plan_contexts(plan, ast)
    assert set(snapshots) == {context_id}
    assert "execution_id" not in snapshots[context_id].to_json()
