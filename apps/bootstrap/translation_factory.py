"""Static composition registry for the admitted translation provider."""
from collections.abc import Callable
from typing import Any

from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
from apps.document_translation import translate_document
from apps.lab import r5_t2_preparation as prep
from apps.lab import r5_t2_session as session
from apps.lab import r5_t2_effect as effect
from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import RestoredUnit
from infra.adapters.index_translate_runtime import IndexTranslateResources

Supervisor = Callable[
    [IndexTranslateResources, PreparedDocument, tuple[tuple[bytes, bytes, str], ...],
     bytes, tuple[tuple[effect.ReservedEffect, str], ...]],
    tuple[tuple[tuple[bytes, str], ...], tuple[str, ...], dict[str, Any]],
]
_REGISTRY = {TranslationProviderId.INDEX_TRANSLATE: session.execute_document}


def translate_configured_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    measurements: tuple[tuple[bytes, bytes, str], ...], vocabulary_json: bytes,
    mandates: tuple[tuple[bytes, str], ...], supervise: Supervisor,
) -> tuple[RestoredUnit, ...]:
    """Development wiring; supervisor and mandates must be established externally."""
    provider = _REGISTRY.get(config.provider_id)
    if provider is None or config.profile != prep.profile_digest():
        raise ValueError("unsupported translation provider/profile")
    return translate_document(
        document, lambda prepared: provider(prepared, measurements, vocabulary_json,
                                            mandates, config.resources, supervise))
