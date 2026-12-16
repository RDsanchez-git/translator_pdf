"""Retained independent G4 compilation-service witnesses after G5 retirement."""
import pytest


@pytest.mark.parametrize("case", ["image", "heading", "empty_heading"])
def test_compilation_service_blocks_unverified_representation(case):
    """R6/R8/DC-12: an unverified representation cannot produce a TeX bundle."""
    from hashlib import sha256

    from core.compiler.rendering.mapper import RenderAssetAdapter, RenderGeometryAdapter
    from core.ast.enums import ContentNodeType, HeadingLevel, TranslationStrategy
    from core.ast.models import ASTNode, HeadingPayload, ImagePayload
    from core.compiler.assembler import DocumentAssembler
    from core.compiler.assembly_context import AssemblyExecutionContext
    from core.compiler.exceptions import ASTConsistencyError
    from core.compiler.rendering.mapper import DefaultRenderUnitMapper
    from core.compiler.service import CompilationService
    from core.document_profile.models import (
        InferredDocumentProfile, PageLayout, ProfileDiagnostics, SamplingCoverage,
    )
    from core.execution.ports import ProjectionRecord

    asset = "data/assets/" + sha256(b"synthetic-image").hexdigest() + ".png"
    if case == "image":
        node = ASTNode(
            node_id="figure-1", sequence_id=1, node_type=ContentNodeType.IMAGE,
            strategy=TranslationStrategy.PASSTHROUGH,
            payload=ImagePayload(asset_path=asset),
        )
        selected = asset
        code = "PPPR_G4_IMAGE_WIDTH_UNVERIFIED"
        expected_error = ASTConsistencyError
    else:
        node = ASTNode(
            node_id="heading-1", sequence_id=1, node_type=ContentNodeType.HEADING,
            strategy=TranslationStrategy.TRANSLATE,
            payload=HeadingPayload(
                content="Methods",
                heading_level=HeadingLevel.UNKNOWN if case == "heading" else HeadingLevel.H1,
            ),
        )
        selected = "Methods" if case == "heading" else " "
        code = (
            "PPPR_G4_HEADING_LEVEL_UNVERIFIED" if case == "heading"
            else "PPPR_G4_HEADING_CONTENT_MISSING"
        )
        expected_error = ValueError
    reason = f"{code} node_id={ascii(node.node_id)}"
    context = AssemblyExecutionContext(
        document_id="doc", ast_hash="ast",
        ast_nodes=(node,),
        projections=(ProjectionRecord(node.node_id, selected, 1),),
        projection_version=1,
    )

    class NoFallback:
        def get_verified_payload(self, job_id, chunk_id, expected_sha256):
            pytest.fail("CURRENT projection must not fall back to source")

    class Profiles:
        def get(self, document_id):
            assert document_id == "doc"
            return InferredDocumentProfile(
                layout=PageLayout.DOUBLE_COLUMN, document_type=None,
                physical_diagnostics=ProfileDiagnostics(
                    layout_confidence=1.0, type_confidence=1.0,
                    sampling_coverage=SamplingCoverage.STRICT_SCOPE,
                ),
            )

    repo = NoFallback()
    service = CompilationService(
        DocumentAssembler(repo), repo, Profiles(),
        DefaultRenderUnitMapper(RenderGeometryAdapter(), RenderAssetAdapter()),
    )
    with pytest.raises(expected_error) as error:
        service.compile_document_with_assets(context)
    assert str(error.value) == reason


@pytest.mark.integration
@pytest.mark.parametrize(
    ("total", "missing_indices", "heading", "status"),
    [
        (10, (1,), True, "REJECTED"),
        (20, (1,), True, "DEGRADED"),
        (21, (1,), True, "DEGRADED"),
        (20, (1,), False, "DEGRADED"),
        (10, (1, 2, 3, 4), False, "REJECTED"),
        (20, (), False, "SUCCESS"),
    ],
)
def test_product_assembly_requires_complete_current_projections(
    tmp_path, monkeypatch, total, missing_indices, heading, status,
):
    """H-G4-03/04: historical SHA-valid backing is not final PDF authority."""
    from contextlib import closing
    from hashlib import sha256
    import sqlite3

    from core.compiler.rendering.mapper import RenderAssetAdapter, RenderGeometryAdapter
    from core.ast.enums import ContentNodeType, HeadingLevel, TranslationStrategy
    from core.ast.models import ASTNode, HeadingPayload, ParagraphPayload
    from core.compiler.assembler import AssemblyPolicy, AssemblyStatus, DocumentAssembler
    from core.compiler.assembly_context import AssemblyExecutionContext
    from core.compiler.exceptions import AssemblyRejectedError
    from core.compiler.rendering.mapper import DefaultRenderUnitMapper
    from core.compiler.service import CompilationService
    from core.document_profile.models import InferredDocumentProfile, PageLayout
    from core.execution.ports import ProjectionRecord
    from infra.db.document_repository import SQLiteDocumentRepository

    source = "Original source content."
    digest = sha256(source.encode("utf-8")).hexdigest()
    # Long, distinct identities also falsify truncation of durable evidence.
    nodes = tuple(
        ASTNode(
            node_id=f"node-{i}-" + ("x" * 80 if len(missing_indices) > 1 else ""),
            sequence_id=i,
            node_type=ContentNodeType.HEADING if heading and i == 1 else ContentNodeType.PARAGRAPH,
            strategy=TranslationStrategy.TRANSLATE,
            payload=(
                HeadingPayload(content=source, heading_level=HeadingLevel.H1)
                if heading and i == 1 else ParagraphPayload(content=source)
            ),
            control_plane={"chunk_id": f"legacy-{i}", "payload_sha256": digest},
        )
        for i in range(1, total + 1)
    )
    context = AssemblyExecutionContext(
        document_id="doc", ast_hash="ast", ast_nodes=nodes,
        projections=tuple(
            ProjectionRecord(n.node_id, f"Texto seleccionado {n.sequence_id}.", 1)
            for n in nodes if n.sequence_id not in missing_indices
        ),
        projection_version=1,
    )

    class Profiles:
        def get(self, document_id):
            assert document_id == "doc"
            return InferredDocumentProfile(layout=PageLayout.SINGLE_COLUMN, document_type=None)

    with closing(sqlite3.connect(tmp_path / "backing.db")) as backing:
        repository = SQLiteDocumentRepository(backing)
        with backing:
            backing.executemany(
                "INSERT INTO original_chunks (job_id,chunk_id,payload,payload_sha256) VALUES (?,?,?,?)",
                [("doc", f"legacy-{i}", source, digest) for i in missing_indices],
            )
        # Establish independently that the historical fallback is available
        # and passes the actual repository's integrity checks.
        for i in missing_indices:
            assert repository.get_verified_payload("doc", f"legacy-{i}", digest) == source

        def forbidden_fallback(*args, **kwargs):
            pytest.fail("Product compilation must not read historical backing")

        monkeypatch.setattr(repository, "get_verified_payload", forbidden_fallback)
        assembler = DocumentAssembler(
            repository, policy=AssemblyPolicy(tolerance_ratio=0.05, allow_fallback=True),
        )
        decision = assembler.assemble(context)
        assert decision.status == AssemblyStatus[status]
        assert decision.is_accepted == (status != "REJECTED")
        assert decision.missing_node_ids == tuple(
            n.node_id for n in nodes if n.sequence_id in missing_indices
        )
        service = CompilationService(
            assembler, repository, Profiles(),
            DefaultRenderUnitMapper(RenderGeometryAdapter(), RenderAssetAdapter()),
        )
        if status == "SUCCESS":
            tex, image_assets = service.compile_document_with_assets(context)
            assert source not in tex
            assert all(f"Texto seleccionado {i}." in tex for i in range(1, total + 1))
            assert image_assets == ()
        else:
            with pytest.raises(AssemblyRejectedError) as error:
                service.compile_document_with_assets(context)
            missing = ascii(decision.missing_node_ids)
            expected = (
                f"PPPR_G4_DEGRADED_ASSEMBLY_FORBIDDEN missing_node_ids={missing}"
                if status == "DEGRADED" else
                f"PPPR_G4_ASSEMBLY_REJECTED missing_node_ids={missing}; reason={decision.rejection_reason}"
            )
            assert str(error.value) == expected
            if len(missing_indices) > 1:
                assert len(expected) > 250


def test_missing_projection_blocks_compilation_service():
    """A missing CURRENT projection fails at the real resolver and compilation boundary."""
    from typing import NoReturn

    from core.ast.enums import ContentNodeType
    from core.ast.models import ASTNode, ParagraphPayload
    from core.compiler.assembler import AssemblyPolicy, DocumentAssembler
    from core.compiler.context_resolver import CQRSAssemblyContextResolver
    from core.compiler.exceptions import AssemblyRejectedError
    from core.compiler.rendering.models import RenderUnit
    from core.compiler.service import CompilationService
    from core.document_profile.models import InferredDocumentProfile
    from core.execution.ports import ProjectionRecord, ProjectionStatus

    class AstProvider:
        def get_document_ast(self, document_id, ast_hash):
            assert (document_id, ast_hash) == ("doc", "ast")
            return [ASTNode(
                node_id="missing_translate", sequence_id=1,
                node_type=ContentNodeType.PARAGRAPH,
                payload=ParagraphPayload(content="Scientific source text."),
            )]

    class EmptyMaterialized:
        """Empty CURRENT projection view; all other operations are forbidden."""

        def get_projection_status(
            self, document_id: str, ast_hash: str, node_id: str, required_version: int,
        ) -> ProjectionStatus:
            raise AssertionError("G5_MISSING_PROJECTION_UNEXPECTED_STATUS_READ")

        def upsert_projection(
            self, document_id: str, ast_hash: str, node_id: str,
            content_hash: str, normalized_text: str, normalized_hash: str,
            projection_v: int,
        ) -> None:
            raise AssertionError("G5_MISSING_PROJECTION_UNEXPECTED_PROJECTION_WRITE")

        def get_assemblable_chunks(
            self, document_id: str, ast_hash: str,
            expected_node_ids: list[str], required_projection_v: int,
        ) -> list[ProjectionRecord]:
            assert (document_id, ast_hash) == ("doc", "ast")
            assert expected_node_ids == ["missing_translate"]
            assert required_projection_v == 1
            return []

    class NeverInvoked:
        """Fail immediately if a service below the projection gate is reached."""

        def _forbid(self, method: str) -> NoReturn:
            raise AssertionError("G5_MISSING_PROJECTION_UNEXPECTED_SIDE_EFFECT:" + method)

        # Structural ports used by the assembler and compilation service.
        def get_verified_payload(
            self, job_id: str, chunk_id: str, expected_sha256: str,
        ) -> str:
            self._forbid("get_verified_payload")

        def save(self, document_id: str, profile: InferredDocumentProfile) -> None:
            self._forbid("save")

        def get(self, document_id: str) -> InferredDocumentProfile | None:
            self._forbid("get")

        def map_to_unit(self, nodes: list[ASTNode], final_text: str) -> RenderUnit:
            self._forbid("map_to_unit")

        def __getattr__(self, name: str) -> NoReturn:
            self._forbid(name)

    no_side_effects = NeverInvoked()
    compilation = CompilationService(
        assembler=DocumentAssembler(
            repository=no_side_effects,
            policy=AssemblyPolicy(tolerance_ratio=0.05, allow_fallback=True),
        ),
        payload_repository=no_side_effects,
        profile_store=no_side_effects,
        mapper=no_side_effects,
    )
    resolver = CQRSAssemblyContextResolver(
        ast_provider=AstProvider(), materialized_plane=EmptyMaterialized(),
    )
    context = resolver.resolve("doc", "ast", projection_version=1)
    with pytest.raises(AssemblyRejectedError) as error:
        compilation.compile_document_with_assets(context)

    expected = (
        "PPPR_G4_ASSEMBLY_REJECTED missing_node_ids=('missing_translate',); "
        "reason=Missing ratio 100.00% excede umbral de 5.00%"
    )
    assert str(error.value) == expected
