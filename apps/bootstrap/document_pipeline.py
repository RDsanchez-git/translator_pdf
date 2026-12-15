"""Configured recovery of an existing development PDF; no live dispatch.

Independent capture, measurement, mandate, composition and closure pins are
supplied by the trusted caller. Missing or inconsistent evidence never grants
permission to repeat an effect.
"""
from dataclasses import dataclass
from pathlib import Path

from apps.bootstrap.extraction_config import DocumentExtractionConfiguration
from apps.bootstrap.provider_factory import admit_document_extraction
from apps.bootstrap.translation_config import DocumentTranslationConfiguration
from apps.bootstrap import translation_factory
from apps.document_compilation import (
    CompiledDocument, recover_compiled_document, publish_compiled_document,
)
from apps.lab.r5_t2_preparation import prepare_capture_document
from core.compiler.rendering.document_latex import (
    CaptionAlignment, CaptionSize, Margins, Navigation, Orientation, PageNumbering,
    PageStyle, Paper,
)


@dataclass(frozen=True, slots=True)
class DocumentPipelineConfiguration:
    extraction: DocumentExtractionConfiguration
    translation: DocumentTranslationConfiguration
    paper: Paper = "a4"
    orientation: Orientation = "portrait"
    font_size: int = 11
    margin_mm: Margins = 25
    navigation: Navigation = "flat"
    binding_mm: int = 0
    two_sided: bool = False
    page_style: PageStyle = "plain"
    page_numbering: PageNumbering = "arabic"
    caption_alignment: CaptionAlignment = "normal"
    caption_size: CaptionSize = "small"


def recover_configured_pdf(
    config: DocumentPipelineConfiguration, source: bytes, *,
    capture_case: Path, capture_receipt_pin: str,
    capture_aggregate: Path, capture_aggregate_pin: str,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...],
    composition_pin: str, compilation_workspace: Path, compilation_pin: str,
    scientific_problems: tuple[str, ...] = (), destination: Path | None = None,
) -> CompiledDocument:
    """Recover only the same confirmed subject; optionally deliver its exact PDF."""
    admit_document_extraction(config.extraction)
    translation_factory._admit_configuration(config.translation)
    document = prepare_capture_document(
        capture_case, source, capture_aggregate,
        expected_receipt_sha256=capture_receipt_pin,
        expected_aggregate_sha256=capture_aggregate_pin,
        scientific_problems=scientific_problems,
    )
    composition = translation_factory.recover_native_composition(
        config.translation, document, vocabulary_json, measurement_folder,
        measurement_pin, mandates,
        paper=config.paper, orientation=config.orientation, font_size=config.font_size,
        margin_mm=config.margin_mm, navigation=config.navigation, binding_mm=config.binding_mm,
        two_sided=config.two_sided, page_style=config.page_style,
        page_numbering=config.page_numbering, caption_alignment=config.caption_alignment,
        caption_size=config.caption_size,
    )
    if destination is None:
        return recover_compiled_document(
            composition, composition_pin, compilation_workspace, compilation_pin)
    return publish_compiled_document(
        composition, composition_pin, compilation_workspace, compilation_pin, destination)
