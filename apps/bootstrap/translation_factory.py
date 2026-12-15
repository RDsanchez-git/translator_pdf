"""Static composition registry for the admitted translation provider."""
from collections.abc import Callable
from dataclasses import dataclass
import ntpath
from typing import Any, Literal
from pathlib import Path

from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
from apps.document_translation import translate_document
from apps.lab import r5_t2_preparation as prep
from apps.lab import r5_t2_session as session
from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_supervision as supervision
from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import RestoredUnit, require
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


@dataclass(frozen=True, slots=True)
class RecoveredTranslation:
    effect_digest: str
    objective_digest: str
    state: Literal["RECOVERED", "UNRESERVED", "UNKNOWN", "NOT_STARTED", "BLOCKED"]
    restored: RestoredUnit | None = None
    reason: str = ""


def recover_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...],
) -> tuple[RecoveredTranslation, ...]:
    """Observe the existing authority after physical closure, without writing.

    The caller supplies the admitted measurement and independent mandate pins.
    This is not a transactional snapshot, an execution permit or a retry plan.
    In particular UNRESERVED describes local absence, not a proven no-start.
    """
    if config.provider_id not in _REGISTRY or config.profile != prep.profile_digest():
        raise ValueError("unsupported translation provider/profile")
    require(ntpath.normcase(str(config.resources.model)) == ntpath.normcase(effect._model()),
            "model differs from effect authority")
    measurements = supervision.admit_measurement(
        measurement_folder, measurement_pin, document, vocabulary_json, config.resources)
    requests = prep.prepare_document_requests(document, measurements, vocabulary_json)
    objectives = prep.prepare_document_objectives(document)
    require(len(mandates) == len(requests), "document mandate coverage mismatch")
    effects = tuple(effect.effect_digest(request) for request in requests)
    require(len(set(effects)) == len(effects), "duplicate document effect")
    previous = tuple(effect._validate(request, mandate, pin, allow_retake=True)
                     for request, (mandate, pin) in zip(requests, mandates, strict=True))

    rows: list[RecoveredTranslation] = []
    for request, objective, (prompt, _, _), (mandate, pin), predecessor, digest in zip(
            requests, objectives, measurements, mandates, previous, effects, strict=True):
        folder = effect._location(request)
        key = (digest, objective.digest)
        try:
            effect._directory(folder.parent.parent)
            if effect._exists(folder.parent):
                effect._directory(folder.parent)
            if not effect._exists(folder):
                require(predecessor is None, "retake predecessor absent")
                rows.append(RecoveredTranslation(*key, "UNRESERVED"))
                continue
            effect._directory(folder)
            retake = folder / "retake"
            if predecessor is not None:
                effect._first_closure(request, predecessor)
                if not effect._exists(retake):
                    rows.append(RecoveredTranslation(*key, "NOT_STARTED"))
                    continue
                folder = retake
                effect._directory(folder)
            else:
                require(not effect._exists(retake), "selected attempt conflicts with retake")
            if not effect._exists(folder / "receipt.json"):
                rows.append(RecoveredTranslation(*key, "UNKNOWN",
                                                  reason="no confirmed receipt"))
                continue
            restored = effect.recover(request, mandate, pin, prompt, objective)
            rows.append(RecoveredTranslation(*key, "RECOVERED", restored))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            # Invalid or unreadable custody is never permission to rerun.
            rows.append(RecoveredTranslation(*key, "BLOCKED", reason=str(exc)))
    return tuple(rows)
