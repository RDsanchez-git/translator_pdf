"""Static composition registry for the admitted translation provider."""
from collections.abc import Callable
from typing import Any
from pathlib import Path

from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
from apps.document_translation import translate_document
from apps.lab import r5_t2_preparation as prep
from apps.lab import r5_t2_session as session
from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_supervision as supervision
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


def translate_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...], generation_folder: Path,
) -> tuple[RestoredUnit, ...]:
    """Concrete development entry: no arbitrary supervisor, no implicit mandate."""
    if config.provider_id not in _REGISTRY or config.profile != prep.profile_digest():
        raise ValueError("unsupported translation provider/profile")
    measurements = supervision.admit_measurement(
        measurement_folder, measurement_pin, document, vocabulary_json, config.resources)
    candidates = prep.prepare_document_requests(document, measurements, vocabulary_json)
    supervision.validate_generation_folder(generation_folder, measurement_folder, config.resources, candidates)

    def supervise(resources: IndexTranslateResources, prepared: PreparedDocument,
                  measured: tuple[tuple[bytes, bytes, str], ...], vocabulary: bytes,
                  reservations: tuple[tuple[effect.ReservedEffect, str], ...],
                  ) -> tuple[tuple[tuple[bytes, str], ...], tuple[str, ...], dict[str, Any]]:
        return supervision.supervise_generation(resources, prepared, measured, vocabulary,
                                                reservations, measurement_folder,
                                                measurement_pin, generation_folder)

    return translate_configured_document(config, document, measurements, vocabulary_json,
                                         mandates, supervise)
