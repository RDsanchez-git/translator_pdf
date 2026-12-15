"""Shared historical extraction, profiling and healing wiring.

The excluded R1 executor and its composition root have been retired.
These factories remain for their existing consumers.
"""
import os

from infra.adapters.pdf_parser import PdfParserAdapter

from core.ast.models import ASTNode

from core.ast.builder import FlatASTBuilder

# Validación y curación (NADR-04: sin LegacyValidatorAdapter)
from core.validation.pipeline import ValidationPipeline
from core.healing.pipeline import HealingPipeline
from core.healing.strategies.markdown_leakage import MarkdownLeakageHealingStrategy
from core.healing.strategies.meta_text_leakage import MetaTextLeakageHealingStrategy
from core.healing.strategies.structural import EOFBraceClosureStrategy, EOFMathClosureStrategy
from core.healing.config import HealingPolicy

# Layout validation (NADR-04 §5.1 R1)
from core.layout.validator import DocumentLayoutValidator

from core.document_profile.profiler import HeuristicDocumentProfiler
from core.document_profile.detectors.layout import HeuristicLayoutDetector
from core.document_profile.detectors.semantic import HeuristicTypeDetector
from infra.adapters.ast_profiling import NodeGeometryAdapter, NodeSemanticAdapter, FirstPagesSamplingPolicy

from core.domain.document import DocumentLayout
from core.layout.models import LayoutBlockCollection

from apps.bootstrap.extraction_config import ExtractionConfiguration, ExtractionProviderId
from apps.bootstrap.provider_factory import ExtractionProviderFactory


from core.layout.models import LayoutBlockDraft
from core.domain.document import LayoutBlock


def build_healing_pipeline(validation_pipeline: ValidationPipeline) -> HealingPipeline:
    """
    NADR-04: HealingPipeline se construye SOBRE la misma instancia de ValidationPipeline.
    Nunca dos ValidationPipeline distintos.
    """
    policy = HealingPolicy()
    strategies = [
        MarkdownLeakageHealingStrategy(),
        MetaTextLeakageHealingStrategy(),
        EOFBraceClosureStrategy(policy=policy),
        EOFMathClosureStrategy(policy=policy)
    ]
    return HealingPipeline(validation_pipeline, strategies)


def build_document_profiler() -> HeuristicDocumentProfiler:
    """Ensambla el servicio de perfilado inyectando configuración de infraestructura."""
    max_sampling_pages = int(os.getenv("PROFILER_MAX_SAMPLING_PAGES", "5"))

    geom_adapter = NodeGeometryAdapter()
    semantic_adapter = NodeSemanticAdapter()

    sampler = FirstPagesSamplingPolicy(geom_extractor=geom_adapter, max_pages=max_sampling_pages)
    layout_detector = HeuristicLayoutDetector(geom_extractor=geom_adapter)
    type_detector = HeuristicTypeDetector(semantic_adapter=semantic_adapter)

    return HeuristicDocumentProfiler(
        layout_detector=layout_detector,
        type_detector=type_detector,
        sampler=sampler
    )

def build_extraction_pipeline(config: ExtractionConfiguration | None = None) -> PdfParserAdapter:
    """
    Factoría única del pipeline de extracción de producción.
    """
    if config is None:
        config = ExtractionConfiguration(provider_id=ExtractionProviderId.PYMUPDF)
    
    provider = ExtractionProviderFactory.create(config.provider_id)
    mapper = FlatASTBuilder()
    layout_validator = DocumentLayoutValidator()

    def _layout_block_to_draft(
        block: LayoutBlock,
        page_number: int,
        reading_order: int,
        source_document: str,
        page_width: float | None,
        page_height: float | None,
    ) -> LayoutBlockDraft:
        """
        Traduce LayoutBlock (dominio) a LayoutBlockDraft (DTO de FlatASTBuilder).
        
        DF-12: LayoutBlockDraft pertenece al legacy DocumentLayoutBuilder (zombi).
        Este mapper es transicional. En Gate 3, FlatASTBuilder debe consumir
        LayoutBlock directamente, eliminando LayoutBlockDraft y LayoutBlockCollection.
        """
        return LayoutBlockDraft(
            block_id=block.block_id,
            logical_type=block.logical_type.value,
            content=block.content.normalized,
            bbox=block.bbox,  # Ausencia real: no fabricar un bbox unitario.
            source_document=source_document,
            page_width=page_width,
            page_height=page_height,
            confidence=block.metadata.confidence.ocr if block.metadata.confidence else 1.0,
            provider_native_id=str(block.metadata.provider.native_block_index) if block.metadata.provider else None,
            page_index=page_number,
            column_index=block.metadata.spatial.column_index if block.metadata.spatial else 0,
        )

    def _adapter_mapper(document_layout: DocumentLayout) -> list[ASTNode]:
        """Valida el layout, traduce bloques y construye el AST."""
        report = layout_validator.validate(document_layout)
        if not report.is_valid:
            error_summary = "; ".join(report.errors)
            raise ValueError(f"LAYOUT_VALIDATION_FAILED: {error_summary}")

        # DF-12: Traducción explícita LayoutBlock → LayoutBlockDraft
        draft_blocks: list[LayoutBlockDraft] = []
        reading_order = 0
        for page in document_layout.pages:
            for block in page.blocks:
                draft = _layout_block_to_draft(
                    block,
                    page.page_number,
                    reading_order,
                    document_layout.source_path,
                    page.dimensions.width if page.dimensions_accredited else None,
                    page.dimensions.height if page.dimensions_accredited else None,
                )
                draft_blocks.append(draft)
                reading_order += 1
        
        collection = LayoutBlockCollection(blocks=draft_blocks)
        return mapper.build(collection)

    return PdfParserAdapter(
        provider=provider,
        layout_to_ast_mapper=_adapter_mapper
    )
