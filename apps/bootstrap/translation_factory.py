"""Static composition registry for the admitted translation provider."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import ntpath
from typing import Any, Literal, TYPE_CHECKING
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

if TYPE_CHECKING:
    from apps.document_reconstruction import RecoveredComposition
    from core.compiler.rendering.document_latex import (
        CaptionAlignment, CaptionSize, DocumentClass, Margins, Navigation, Orientation, PageNumbering,
        PageStyle, Paper,
    )

Supervisor = Callable[
    [IndexTranslateResources, PreparedDocument, tuple[tuple[bytes, bytes, str], ...],
     bytes, tuple[tuple[effect.ReservedEffect, str], ...]],
    tuple[tuple[tuple[bytes, str], ...], tuple[str, ...], dict[str, Any]],
]
_REGISTRY = {TranslationProviderId.INDEX_TRANSLATE: session.execute_document}


def _admit_configuration(config: DocumentTranslationConfiguration) -> None:
    if config.provider_id not in _REGISTRY or config.profile != prep.profile_digest():
        raise ValueError("unsupported translation provider/profile")
    require(ntpath.normcase(str(config.resources.model)) == ntpath.normcase(effect._model()),
            "model differs from effect authority")


def measure_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, mandate: bytes, mandate_pin: str,
) -> tuple[tuple[bytes, bytes, str], ...]:
    """One explicitly mandated vocabulary-only session; no generation permission."""
    _admit_configuration(config)
    return supervision.measure_supervised(
        document, vocabulary_json, config.resources, measurement_folder, mandate, mandate_pin)


def _admit_native_measurements(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
) -> tuple[tuple[bytes, bytes, str], ...]:
    _admit_configuration(config)
    return supervision.admit_measurement(
        measurement_folder, measurement_pin, document, vocabulary_json, config.resources)


def translate_configured_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    measurements: tuple[tuple[bytes, bytes, str], ...], vocabulary_json: bytes,
    mandates: tuple[tuple[bytes, str], ...], supervise: Supervisor,
    *, selection: tuple[str, ...] | None = None, available_ram: int | None = None,
) -> tuple[RestoredUnit, ...]:
    """Development wiring; supervisor and mandates must be established externally."""
    _admit_configuration(config)
    provider = _REGISTRY[config.provider_id]
    return translate_document(
        document, lambda prepared: provider(prepared, measurements, vocabulary_json,
                                            mandates, config.resources, supervise, selection=selection,
                                            available_ram=available_ram))


class GenerationNotStarted(RuntimeError):
    """Positive pre-Job RAM closure retained by the trusted operation caller."""


def translate_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...], generation_folder: Path,
    *, selection: tuple[str, ...] | None = None,
    batch: range | None = None,
    cancel: Callable[[], bool] | None = None,
    on_closed: Callable[[str], None] | None = None,
    on_not_started: Callable[[tuple[str, ...]], None] | None = None,
) -> tuple[RestoredUnit, ...]:
    """Concrete development entry: no arbitrary supervisor, no implicit mandate."""
    measurements = _admit_native_measurements(
        config, document, vocabulary_json, measurement_folder, measurement_pin)
    candidates = effect.authority_requests(document, measurements, vocabulary_json, mandates)
    supervision.validate_generation_folder(generation_folder, measurement_folder, config.resources, candidates)
    indices = effect._selected_indices(candidates, selection)
    require(len(mandates) == len(candidates), "document mandate coverage mismatch")
    predecessors = tuple(effect._validate(candidates[i], *mandates[i], allow_retake=True)
                         for i in indices)
    available_ram: int | None = None
    if any(pin is not None for pin in predecessors) or on_not_started is not None:
        host.require_host()
        ram, _ = host.memory()
        required = 6 * host.GIB + 128 * host.MIB
        require(type(ram) is int and ram > 0, "invalid RAM observation")
        if any(pin is not None for pin in predecessors):
            if ram < required:
                raise GenerationNotStarted("generation RAM guard not remediated")
            available_ram = ram
        elif ram < required:
            # This branch is before any Job creation, worker launch or server call.
            # Retain positive per-effect proof, not an inferred missing STARTED.
            assert on_not_started is not None
            reservations = effect.reserve_document(document, measurements, vocabulary_json,
                                                   mandates, selection=selection, batch=batch)
            pins: list[str] = []
            for reservation, _ in reservations:
                proof = effect._json({"state": "NOT_STARTED", "phase": "PRE_JOB",
                                      "cause": "RAM guard", "job_created": False,
                                      "worker_launch_attempted": False, "available_ram": ram,
                                      "required_ram": required,
                                      **effect._binding(reservation.request, reservation.mandate)})
                pin = prep.sha(proof)
                effect.close_not_started(reservation, proof, pin)
                pins.append(pin)
            on_not_started(tuple(pins))
            raise GenerationNotStarted("generation RAM guard before Job")

    def supervise(resources: IndexTranslateResources, prepared: PreparedDocument,
                  measured: tuple[tuple[bytes, bytes, str], ...], vocabulary: bytes,
                  reservations: tuple[tuple[effect.ReservedEffect, str], ...],
                  ) -> tuple[tuple[tuple[bytes, str], ...], tuple[str, ...], dict[str, Any]]:
        result = supervision.supervise_generation(resources, prepared, measured, vocabulary,
                                                reservations, measurement_folder,
                                                measurement_pin, generation_folder, selection=selection,
                                                **({"cancel": cancel} if cancel is not None else {}))
        if on_closed is not None:
            on_closed(host.sha(generation_folder / "supervision.json"))
        return result

    if batch is not None:
        # A confirmed slice contains measured leaves, never a complete translation.
        _admit_configuration(config)
        return _REGISTRY[config.provider_id](document, measurements, vocabulary_json, mandates,
            config.resources, supervise, selection=selection, available_ram=available_ram, batch=batch)
    return translate_configured_document(config, document, measurements, vocabulary_json,
                                         mandates, supervise, selection=selection, available_ram=available_ram)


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
    rows, _, _ = _observe_native_document(
        config, document, vocabulary_json, measurement_folder, measurement_pin, mandates)
    return rows


def _observe_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...],
) -> tuple[tuple[RecoveredTranslation, ...], tuple[prep.PreparedRequest, ...], tuple[str | None, ...]]:
    measurements = _admit_native_measurements(
        config, document, vocabulary_json, measurement_folder, measurement_pin)
    requests = effect.authority_requests(document, measurements, vocabulary_json, mandates)
    objectives = prep.measured_objectives(document, measurements)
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
    return tuple(rows), requests, previous


@dataclass(frozen=True, slots=True)
class TranslationUncertainty:
    translation: RecoveredTranslation
    attempt: Literal["initial", "retake", "restart"]
    mandate_pin: str
    first_detected_at: datetime | None
    custody_verified: bool | None
    escalation_due: bool
    evidence: str | None = None


def _unknown_evidence(request: prep.PreparedRequest, mandate: bytes, folder: Path, complete: bool) -> str:
    """Diagnostic observations only. Even an empty reservation cannot authorize replay."""
    if not complete:
        return "INCOMPLETE_RESERVATION"
    try:
        entered = effect._exists(folder / "ENTRY.json")
        started = effect._exists(folder / "STARTED.json")
        transport = effect._exists(effect.transport_path(folder, request))
        if not entered:
            return "INVALID_EVIDENCE" if started or transport else "RESERVED_ONLY"
        if effect.read_regular(folder / "ENTRY.json") != effect._entered(request, mandate):
            return "INVALID_EVIDENCE"
        if not started:
            return "INVALID_EVIDENCE" if transport else "ENTERED"
        effect._started(request, mandate, folder)
        return "TRANSPORT_PRESENT" if transport else "STARTED"
    except (OSError, ValueError, RuntimeError):
        return "INVALID_EVIDENCE"


def record_native_uncertainties(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...], *, observed_at: datetime,
    escalate_after_seconds: int,
) -> tuple[TranslationUncertainty, ...]:
    """Record first UNKNOWN observations after closure, never authorize another effect.

    The trusted serial caller supplies UTC observation time and the escalation
    threshold. Reentry preserves the original record. This is not a scheduler
    or an atomic document-wide write; an invalid record fails explicitly.
    """
    require(isinstance(observed_at, datetime) and observed_at.utcoffset() == timedelta(0),
            "UTC observation time required")
    require(type(escalate_after_seconds) is int and escalate_after_seconds >= 0,
            "invalid escalation threshold")
    now = observed_at.astimezone(timezone.utc)
    rows, requests, previous = _observe_native_document(
        config, document, vocabulary_json, measurement_folder, measurement_pin, mandates)
    result: list[TranslationUncertainty] = []
    for row, request, (mandate, pin), predecessor in zip(rows, requests, mandates, previous, strict=True):
        attempt: Literal["initial", "retake", "restart"] = "retake" if predecessor is not None else "initial"
        first: datetime | None = None
        verified: bool | None = None
        evidence = None
        if row.state in ("UNKNOWN", "RECOVERED"):
            folder = effect._location(request)
            if predecessor is not None:
                folder = folder / "retake"
            effect._directory(folder)
            if folder.name.startswith("restart."):
                attempt = "restart"
            record = folder / "uncertainty.json"
            binding = {"contract": "r5.t2.uncertainty.v1", "attempt": attempt,
                       **effect._binding(request, mandate)}
            if row.state == "UNKNOWN":
                for name, expected in (("mandate.json", mandate), ("request.json", request.body)):
                    path = folder / name
                    if effect._exists(path):
                        require(effect.read_regular(path) == expected, "uncertain custody bytes differ")
                complete = (effect._verify_files(request, mandate, folder)
                            if effect._exists(folder / "attempt.json") else False)
                evidence = _unknown_evidence(request, mandate, folder, complete)
            else:
                complete = False  # no new observation to record for a confirmed result
            if effect._exists(record):
                raw = supervision._read(record, 4096)
                value = json.loads(raw)
                require(isinstance(value, dict) and type(value.get("custody_verified")) is bool
                        and isinstance(value.get("first_detected_at"), str), "invalid uncertainty record")
                first = datetime.fromisoformat(value["first_detected_at"])
                verified = value["custody_verified"]
                require(first.utcoffset() == timedelta(0)
                        and raw == effect._json({**binding, "first_detected_at": first.isoformat(),
                                                 "custody_verified": verified}),
                        "uncertainty record binding differs")
                require(now >= first, "observation precedes first detection")
            elif row.state == "UNKNOWN":
                first, verified = now, complete
                effect._write_receipt(record, effect._json({**binding, "first_detected_at": first.isoformat(),
                                                     "custody_verified": verified}))
        due = row.state == "BLOCKED" or (row.state == "UNKNOWN" and first is not None
                                         and (now - first).total_seconds() >= escalate_after_seconds)
        result.append(TranslationUncertainty(row, attempt, pin, first, verified, due, evidence))
    return tuple(result)


def reconcile_native_document(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...], generation_folder: Path, generation_pin: str,
    *, selection: tuple[str, ...] | None = None, batch: range | None = None,
) -> tuple[RestoredUnit, ...]:
    """Complete missing receipts from an independently pinned normal closure.

    Trusted serial caller, quiescent authority, original attempt mandates.
    No generation, retake, process launch or replacement of existing receipts.
    """
    measured = _admit_native_measurements(
        config, document, vocabulary_json, measurement_folder, measurement_pin)
    candidates, indices = effect._admit_selection(
        document, measured, vocabulary_json, mandates, selection, allow_selected_retake=True, batch=batch)
    predecessors = tuple(effect._validate(candidates[i], *mandates[i], allow_retake=True) for i in indices)
    reservations = tuple((effect.ReservedEffect(
        candidates[i], mandates[i][0],
        effect._location(candidates[i]) / "retake" if previous is not None else effect._location(candidates[i])),
        mandates[i][1]) for i, previous in zip(indices, predecessors, strict=True))
    effect._verify_document_reservations(tuple(candidates[i] for i in indices), reservations)
    require(all(previous is not None or not effect._exists(r.directory / "retake")
                for (r, _), previous in zip(reservations, predecessors, strict=True)),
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

    request_raw = supervision._read(folder / "request.json", supervision.OUTPUT_BYTES)
    request = supervision._closed_request(
        request_raw, supervision._generation_request(document, vocabulary_json, config.resources,
                                                     measurement_folder, measurement_pin, reservations,
                                                     selection=selection))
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
    _, transports = supervision._generation_outputs(
        folder, document, measured, vocabulary_json, config.resources.model,
        reservations, prep.sha(request_raw), prep.sha(binding),
        result_pin=report["result_sha256"], selection=selection)

    closure = {k: report[k] for k in ("worker_returncode", "active_processes_at_return",
                                     "active_processes_before_close", "job_closed", "errors")}
    closure["server_stopped"] = True
    restored = effect.confirm_document(document, measured, vocabulary_json, reservations,
                                       transports, closure, allow_existing=True, selection=selection)
    return restored if selection is None or batch is not None else effect.recover_document(
        document, measured, vocabulary_json, mandates)


def recover_native_composition(
    config: DocumentTranslationConfiguration, document: PreparedDocument,
    vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
    mandates: tuple[tuple[bytes, str], ...],
    *,
    paper: Paper = "a4",
    orientation: Orientation = "portrait",
    font_size: int = 11,
    margin_mm: Margins = 25,
    navigation: Navigation = "flat",
    binding_mm: int = 0,
    two_sided: bool = False,
    page_style: PageStyle = "plain",
    page_numbering: PageNumbering = "arabic",
    caption_alignment: CaptionAlignment = "normal",
    caption_size: CaptionSize = "small",
    document_class: DocumentClass = "article",
) -> RecoveredComposition:
    """Compose only from a pinned measurement and existing complete confirmations."""
    measured = _admit_native_measurements(
        config, document, vocabulary_json, measurement_folder, measurement_pin)
    # Keep the translation-only entry independent of the composition imports.
    from apps.document_reconstruction import recover_composition

    return recover_composition(
        document, measured, vocabulary_json, mandates,
        paper=paper, orientation=orientation, font_size=font_size,
        margin_mm=margin_mm, navigation=navigation, binding_mm=binding_mm,
        two_sided=two_sided, page_style=page_style, page_numbering=page_numbering,
        caption_alignment=caption_alignment, caption_size=caption_size, document_class=document_class,
    )
