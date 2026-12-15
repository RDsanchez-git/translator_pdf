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
from apps.lab import r5_t2_snapshot as snapshot
from infra.adapters import mineru_host as host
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


def reconcile_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...], generation_folder: Path, generation_pin: str,
) -> tuple[RestoredUnit, ...]:
    """Complete missing receipts from an independently pinned normal closure.

    Trusted serial caller, quiescent authority, original ordinary mandates.
    No generation, retake, process launch or replacement of existing receipts.
    """
    if config.provider_id not in _REGISTRY or config.profile != prep.profile_digest():
        raise ValueError("unsupported translation provider/profile")
    require(ntpath.normcase(str(config.resources.model)) == ntpath.normcase(effect._model()),
            "model differs from effect authority")
    measured = supervision.admit_measurement(
        measurement_folder, measurement_pin, document, vocabulary_json, config.resources)
    candidates = prep.prepare_document_requests(document, measured, vocabulary_json)
    require(len(candidates) == len(mandates), "document mandate coverage mismatch")
    for candidate, (mandate, pin) in zip(candidates, mandates, strict=True):
        effect._validate(candidate, mandate, pin)
    reservations = tuple((effect.ReservedEffect(c, m, effect._location(c)), p)
                         for c, (m, p) in zip(candidates, mandates, strict=True))
    effect._verify_document_reservations(candidates, reservations)
    require(all(not effect._exists(r.directory / "retake") for r, _ in reservations),
            "selected attempt conflicts with retake")

    folder = host.plain(generation_folder)
    report = prep._read_object(
        supervision._read(folder / "supervision.json", supervision.SUMMARY_BYTES), generation_pin)
    normal = {"status": "GENERATION_COMPLETE_UNCONFIRMED", "worker_returncode": 0,
              "active_processes_at_return": 0, "active_processes_before_close": 0,
              "job_closed": True, "errors": []}
    require(all(report.get(k) == v and type(report.get(k)) is type(v)
                for k, v in normal.items()), "generation closure differs")
    for key, name in (("log_sha256", "worker.log"), ("result_sha256", "worker_result.json"),
                      ("gate_sha256", "job_assigned.json"), ("proof_sha256", "job_membership.json")):
        require(host.sha(folder / name) == report[key], "generation custody differs")

    expected = {"request.json", "mandate.json", "document.json", "vocabulary.json",
                "job_assigned.json", "job_membership.json", "worker_result.json",
                "worker.log", "llama-server.log", "local_temp", "temp", "supervision.json"}
    expected.update(f"{i:06d}.observation.json" for i in range(1, len(candidates) + 1))
    require({p.name for p in folder.iterdir()} == expected, "generation file coverage differs")
    for p in folder.iterdir():
        require(host.plain(p).is_dir() if p.name in ("local_temp", "temp")
                else host.plain(p).is_file(), "generation artifact type differs")
    request = supervision._generation_request(document, vocabulary_json, config.resources,
                                              measurement_folder, measurement_pin, reservations)
    request_raw = supervision._canonical(request)
    binding = supervision._canonical(request["effects"])
    raw, _ = snapshot.encode_document(document)
    for name, data in (("request.json", request_raw), ("mandate.json", binding),
                       ("document.json", raw), ("vocabulary.json", vocabulary_json)):
        require(supervision._read(folder / name, len(data)) == data, "generation input differs")
    gate = host.load(folder / "job_assigned.json")
    require(gate["mode"] == "capture"
            and gate["helper_sha256"] == request["code"]["apps/lab/r5_t2_supervision.py"],
            "generation gate differs")
    host.verify_proof(host.load(folder / "job_membership.json"), gate)
    result = prep._read_object(
        supervision._read(folder / "worker_result.json", supervision.OUTPUT_BYTES),
        report["result_sha256"])
    require(result["request"] == prep.sha(request_raw) and result["mandate"] == prep.sha(binding),
            "generation result binding differs")
    server = result["server"]
    require(server["model_launch_attempted"] is True and server["server_stopped"] is True
            and server["intentional_server_termination"] is True
            and type(server["server_returncode"]) is int, "generation server closure differs")
    rows, transports = result["observations"], result["transports"]
    require(isinstance(rows, list) and isinstance(transports, list)
            and len(rows) == len(transports) == len(candidates), "generation result coverage differs")
    observations = tuple((supervision._read(folder / f"{i:06d}.observation.json",
                                           supervision.OUTPUT_BYTES), pin)
                         for i, pin in enumerate(rows, 1))
    session.verify_observations(document, measured, vocabulary_json, config.resources.model, observations)

    closure = {k: report[k] for k in ("worker_returncode", "active_processes_at_return",
                                     "active_processes_before_close", "job_closed", "errors")}
    closure["server_stopped"] = True
    pending: list[tuple[effect.ReservedEffect, str, bytes, dict[str, Any]]] = []
    for (reservation, pin), (prompt, _, _), transport in zip(
            reservations, measured, transports, strict=True):
        candidate, mandate, authority = reservation.request, reservation.mandate, reservation.directory
        started = effect._started(candidate, mandate, authority)
        per_effect = {**closure, "effect": effect.effect_digest(candidate),
                      "started_sha256": prep.sha(started), "transport_sha256": transport,
                      "http_status": 200}
        require(prep.sha(supervision._read(authority / "transport.sse", 16 * host.MIB)) == transport,
                "generation transport pin differs")
        _, receipt = effect._observe(candidate, mandate, prompt, per_effect, authority)
        path = authority / "receipt.json"
        if effect._exists(path):
            require(supervision._read(path, supervision.OUTPUT_BYTES) == effect._json(receipt),
                    "existing receipt conflicts with generation")
        else:
            pending.append((reservation, pin, prompt, per_effect))

    for reservation, pin, prompt, per_effect in pending:
        effect.confirm(reservation.request, reservation.mandate, pin, prompt, per_effect)
    return effect.recover_document(document, measured, vocabulary_json, mandates)
