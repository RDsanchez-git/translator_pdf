from __future__ import annotations

from typing import TYPE_CHECKING

from apps.bootstrap.extraction_config import ExtractionProviderId, DocumentExtractionConfiguration
from apps.document_extraction import extract_and_prepare
from core.chunking.document_preparation import PreparedDocument
from infra.adapters.mineru_execution import MinerUInvocation, extract_mineru
from infra.adapters.mineru_middle import PROFILE
if TYPE_CHECKING:
    from core.extraction.provider import ExtractionProvider
    from core.layout.classification import LayoutClassifier


class ExtractionProviderFactory:
    """
    Factoría de wiring que resuelve proveedores concretos.

    NADR-02 §5.2 R1: La selección del proveedor de extracción MUST estar
    gobernada por una política explícita del sistema.
    NADR-11 §5.1 R1: Este componente pertenece al Composition Root.
    """

    @classmethod
    def create(
        cls,
        provider_id: ExtractionProviderId,
        classifier: LayoutClassifier | None = None,
    ) -> ExtractionProvider:
        if provider_id == ExtractionProviderId.PYMUPDF:
            # Import only the selected historical provider, not when wiring MinerU.
            from infra.extraction.providers.pymupdf_provider import PyMuPDFProvider
            from core.layout.classification import HeuristicLayoutClassifier

            if classifier is None:
                classifier = HeuristicLayoutClassifier()
            return PyMuPDFProvider(classifier=classifier)

        raise ValueError(
            f"ExtractionProviderId no soportado: {provider_id}. "
            f"Disponibles: [PYMUPDF]"
        )

def prepare_configured_document(
    config: DocumentExtractionConfiguration, source: bytes, *,
    invocation: MinerUInvocation,
    scientific_problems: tuple[str, ...] = (),
) -> PreparedDocument:
    """Composition root for the currently supported native development profile.

    Provider-specific resources stay in its configuration; no fallback to the
    legacy AST factory. The common preparation consumer is provider-neutral.
    """
    admit_document_extraction(config)
    return extract_and_prepare(
        source, lambda data: extract_mineru(config.resources, invocation, data),
        expected_profile=config.profile, scientific_problems=scientific_problems,
    )


def admit_document_extraction(config: DocumentExtractionConfiguration) -> None:
    if config.provider_id != ExtractionProviderId.MINERU or config.profile != PROFILE:
        raise ValueError("unsupported extraction provider/profile")
