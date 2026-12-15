"""Common development boundary for independently authorized PDF stages.

Independent capture, measurement, mandate, composition and closure pins are
supplied by the trusted caller. Missing or inconsistent evidence never grants
permission to repeat an effect.
"""
from dataclasses import dataclass
from os.path import abspath
from pathlib import Path

from apps.bootstrap.extraction_config import DocumentExtractionConfiguration
from apps.bootstrap.provider_factory import admit_document_extraction, prepare_configured_document
from apps.bootstrap.translation_config import DocumentTranslationConfiguration
from apps.bootstrap import translation_factory
from apps.document_compilation import (
    CompiledDocument, compile_document, recover_compiled_document, publish_compiled_document,
)
from apps.document_reconstruction import RecoveredComposition
from apps.lab.r5_t2_preparation import prepare_capture_document
from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import RestoredUnit, require
from infra.adapters.mineru_execution import MinerUInvocation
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
    compiler: Path | None = None


def _admit_configuration(config: DocumentPipelineConfiguration) -> None:
    admit_document_extraction(config.extraction)
    translation_factory._admit_configuration(config.translation)


def _admit_document(config: DocumentPipelineConfiguration, document: PreparedDocument) -> None:
    _admit_configuration(config)
    require(document.evidence.profile == config.extraction.profile,
            "document extraction profile differs")


def prepare_configured_pdf(config: DocumentPipelineConfiguration, source: bytes, *,
                           invocation: MinerUInvocation,
                           scientific_problems: tuple[str, ...] = ()) -> PreparedDocument:
    """Prepare a new capture only under the caller's separate native invocation."""
    _admit_configuration(config)
    return prepare_configured_document(config.extraction, source, invocation=invocation,
                                       scientific_problems=scientific_problems)


def measure_configured_pdf(config: DocumentPipelineConfiguration, document: PreparedDocument,
                           vocabulary_json: bytes, measurement_folder: Path,
                           mandate: bytes, mandate_pin: str) -> tuple[tuple[bytes, bytes, str], ...]:
    """Measure only; generation requires its own subsequent call and mandates."""
    _admit_document(config, document)
    return translation_factory.measure_native_document(
        config.translation, document, vocabulary_json, measurement_folder, mandate, mandate_pin)


def translate_configured_pdf(config: DocumentPipelineConfiguration, document: PreparedDocument,
                             vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
                             mandates: tuple[tuple[bytes, str], ...], generation_folder: Path,
                             *, selection: tuple[str, ...] | None = None) -> tuple[RestoredUnit, ...]:
    """Generate under explicit mandates; never compose, compile or retry here."""
    _admit_document(config, document)
    return translation_factory.translate_native_document(
        config.translation, document, vocabulary_json, measurement_folder, measurement_pin,
        mandates, generation_folder, selection=selection)


def compose_configured_pdf(config: DocumentPipelineConfiguration, document: PreparedDocument,
                           vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
                           mandates: tuple[tuple[bytes, str], ...]) -> RecoveredComposition:
    """Shared composition boundary for new confirmations and historical recovery."""
    _admit_document(config, document)
    return translation_factory.recover_native_composition(
        config.translation, document, vocabulary_json, measurement_folder,
        measurement_pin, mandates,
        paper=config.paper, orientation=config.orientation, font_size=config.font_size,
        margin_mm=config.margin_mm, navigation=config.navigation, binding_mm=config.binding_mm,
        two_sided=config.two_sided, page_style=config.page_style,
        page_numbering=config.page_numbering, caption_alignment=config.caption_alignment,
        caption_size=config.caption_size,
    )


def compile_configured_pdf(config: DocumentPipelineConfiguration, composition: RecoveredComposition,
                           composition_pin: str, workspace: Path, *,
                           execution_authorized: bool) -> CompiledDocument:
    """Compile a separately pinned composition; no permission derives from config."""
    _admit_configuration(config)
    require(execution_authorized is True, "compilation authorization required")
    compiler = config.compiler
    if compiler is None:
        raise ValueError("explicit compiler configuration required")
    return compile_document(composition, composition_pin, workspace, compiler)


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
    _admit_configuration(config)
    if destination is not None:
        target = Path(abspath(destination))
        require(not target.is_relative_to(Path(abspath(capture_case)))
                and not target.is_relative_to(Path(abspath(measurement_folder)))
                and target != Path(abspath(capture_aggregate)),
                "PDF destination overlaps input evidence")
    document = prepare_capture_document(
        capture_case, source, capture_aggregate,
        expected_receipt_sha256=capture_receipt_pin,
        expected_aggregate_sha256=capture_aggregate_pin,
        scientific_problems=scientific_problems,
    )
    composition = compose_configured_pdf(
        config, document, vocabulary_json, measurement_folder, measurement_pin, mandates)
    if destination is None:
        return recover_compiled_document(
            composition, composition_pin, compilation_workspace, compilation_pin)
    return publish_compiled_document(
        composition, composition_pin, compilation_workspace, compilation_pin, destination)
