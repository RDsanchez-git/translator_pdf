"""Common development boundary for independently authorized PDF stages.

Independent capture, measurement, mandate, composition and closure pins are
supplied by the trusted caller. Missing or inconsistent evidence never grants
permission to repeat an effect.
"""
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timedelta, timezone
import json
import os
import re
import sys
import time
from typing import Literal
from collections.abc import Callable
from os.path import abspath
from pathlib import Path

from apps.bootstrap.extraction_config import DocumentExtractionConfiguration
from apps.bootstrap.provider_factory import admit_document_extraction, prepare_configured_document
from apps.bootstrap.translation_config import DocumentTranslationConfiguration
from apps.bootstrap import translation_factory
from apps.document_compilation import (
    CompiledDocument, compile_document, recover_compiled_document, publish_compiled_document,
)
from apps.document_coverage import CoverageReport, inspect_capture
from apps.document_reconstruction import RecoveredComposition
from apps.lab.r5_t2_preparation import prepare_capture_document
from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import RestoredUnit, require
from infra.adapters.mineru_execution import MinerUInvocation, preflight_mineru
from infra.adapters.mineru_middle import validate_mineru_visuals
from infra.adapters import mineru_host as host
from apps.lab import r5_t2_effect as effect, r5_t2_preparation as prep
from core.compiler.rendering.document_latex import (
    CaptionAlignment, CaptionSize, DocumentClass, Margins, Navigation, Orientation, PageNumbering,
    PageStyle, Paper, resolve_presentation, validate_render_inputs,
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
    document_class: DocumentClass = "article"


def _admit_configuration(config: DocumentPipelineConfiguration) -> float:
    admit_document_extraction(config.extraction)
    translation_factory._admit_configuration(config.translation)
    return resolve_presentation(
        config.paper, config.orientation, config.font_size, config.margin_mm, config.navigation,
        config.binding_mm, config.two_sided, config.page_style, config.page_numbering,
        config.caption_alignment, config.caption_size, config.document_class)[2]


def _admit_document(config: DocumentPipelineConfiguration, document: PreparedDocument) -> float:
    width = _admit_configuration(config)
    require(document.evidence.profile == config.extraction.profile,
            "document extraction profile differs")
    return width


def _validate_inputs(config: DocumentPipelineConfiguration, document: PreparedDocument) -> None:
    validate_render_inputs(document, _admit_document(config, document))
    validate_mineru_visuals(document.evidence)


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
    _validate_inputs(config, document)
    return translation_factory.measure_native_document(
        config.translation, document, vocabulary_json, measurement_folder, mandate, mandate_pin)


def translate_configured_pdf(config: DocumentPipelineConfiguration, document: PreparedDocument,
                             vocabulary_json: bytes, measurement_folder: Path, measurement_pin: str,
                             mandates: tuple[tuple[bytes, str], ...], generation_folder: Path,
                             *, selection: tuple[str, ...] | None = None) -> tuple[RestoredUnit, ...]:
    """Generate under explicit mandates; never compose, compile or retry here."""
    _validate_inputs(config, document)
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
        caption_size=config.caption_size, document_class=config.document_class,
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


OperationState = Literal["READY", "UNKNOWN", "BLOCKED", "NOT_STARTED", "DELIVERED"]


@dataclass(frozen=True, slots=True)
class DocumentOperationResult:
    stage: str
    state: OperationState
    uncertainties: tuple[translation_factory.TranslationUncertainty, ...] = ()
    compiled: CompiledDocument | None = None
    reason: str = ""
    observations: tuple[translation_factory.RecoveredTranslation, ...] = ()
    coverage: CoverageReport | None = None
    # Invocation diagnostics are not part of the identity of a recovered operation.
    stage_seconds: tuple[tuple[str, float], ...] = field(default=(), compare=False)
    progress_failed: bool = field(default=False, compare=False)


_BATCH_SIZE = 64  # Secondary bound on reservations, not a duration estimate.
_BATCH_TOKENS = 3060
_HEADING_PERCENT = 80
_STAGES = ("preflight", "capture", "measurement", "generation", "compilation")
_OPERATION_ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError)
_COVERAGE_ERRORS = (*_OPERATION_ERRORS, ImportError, AttributeError, OverflowError)


def _generation_windows(units: tuple[tuple[tuple[int, ...], bool], ...]) -> tuple[range, ...]:
    """Pack measured roots in order. Only an oversized root may span windows."""
    costs: list[int] = []
    boundaries: set[int] = set()
    headings: set[int] = set()
    for leaves, heading in units:
        require(bool(leaves) and all(type(n) is int and 0 < n <= _BATCH_TOKENS for n in leaves),
                "invalid generation cost")
        start = len(costs)
        if heading:
            headings.add(start)
        if sum(leaves) > _BATCH_TOKENS or len(leaves) > _BATCH_SIZE:
            boundaries.update(range(start + 1, start + len(leaves)))
        costs.extend(leaves)
        boundaries.add(len(costs))

    windows: list[range] = []
    start = 0
    while start < len(costs):
        tokens = 0
        stop = preferred = start
        for index in range(start, min(start + _BATCH_SIZE, len(costs))):
            tokens += costs[index]
            if tokens > _BATCH_TOKENS:
                break
            if index + 1 in boundaries:
                stop = index + 1
                if stop in headings and 100 * tokens >= _HEADING_PERCENT * _BATCH_TOKENS:
                    preferred = stop
        require(stop > start, "generation window cannot advance")
        if stop < len(costs) and preferred > start:
            stop = preferred
        windows.append(range(start, stop))
        start = stop
    return tuple(windows)


def _plan_generation(document: PreparedDocument, measured: prep.Measurements) -> tuple[range, ...]:
    # Called only after authority_requests has validated the entire native plan.
    groups = prep._groups(document, measured)
    roles = {b.locator: b for b in document.evidence.blocks}
    roots = (roles[b.decision.locator] for b in document.blocks if b.unit is not None)
    rows = iter(measured)
    units = []
    for block, group in zip(roots, groups, strict=True):
        costs = tuple(json.loads(next(rows)[1])["input_tokens"] for _ in group)
        heading = block.parent is None and (block.role == "document_title" or
                  (block.role == "heading" and block.reported_level in (1, 2)))
        units.append((costs, heading))
    return _generation_windows(tuple(units))


def _operation_marker(work: Path, stage: str) -> Path:
    # Adjacent to the dossier, not part of its producer-pinned inventory.
    return work / (stage + ".confirmed.json")


def _operation_paths(config: DocumentPipelineConfiguration, work: Path, destination: Path) -> Path:
    authority = Path.home().absolute() / effect.ROOT_NAME
    require(config.compiler is not None, "explicit compiler configuration required")
    assert config.compiler is not None
    protected = (authority, config.extraction.resources.venv,
                 config.extraction.resources.model_root, config.translation.resources.binroot,
                 config.translation.resources.model, config.translation.resources.runtime_manifest,
                 config.compiler, translation_factory.supervision.ROOT, Path(sys.executable).absolute())
    for path in (work, destination, *protected):
        require(path.is_absolute() and ".." not in path.parts, "absolute operation paths required")
    for path in (work, destination):
        require(not any(path.is_relative_to(p) or p.is_relative_to(path) for p in protected),
                "operation overlaps protected resource or authority")
        require(host.plain(path.parent).is_dir(), "operation parent must exist")
    require(not destination.is_relative_to(work) and not work.is_relative_to(destination)
            and destination.suffix.casefold() == ".pdf", "invalid operation destination")
    if os.path.lexists(destination):
        require(host.plain(destination).is_file(), "invalid existing destination")
    return authority


def _operation_manifest(config: DocumentPipelineConfiguration, source: bytes, vocabulary: bytes,
                        work: Path, destination: Path, scientific_problems: tuple[str, ...]) -> bytes:
    configuration = asdict(config)
    # Retain the byte identity of pre-selector article manifests.
    if config.document_class == "article":
        configuration.pop("document_class")
    return json.dumps({"contract": "r5.document-operation.v5", "generation_batch_size": _BATCH_SIZE,
                       "generation_input_budget": _BATCH_TOKENS, "heading_percent": _HEADING_PERCENT,
                       "source": prep.sha(source),
                       "configuration": configuration, "vocabulary": prep.sha(vocabulary),
                       "work": str(work), "destination": str(destination),
                       "scientific_problems": scientific_problems,
                       "scope": list(_STAGES) + ["delivery"],
                       "digital_layer_declared_reliable": True, "local_processing": True,
                       "personal_use_license_confirmed": True},
                      default=str, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def _operation_confirmation(binding: str, stage: str,
                            pins: tuple[str, ...], selection: tuple[str, ...] | None = None) -> bytes:
    return effect._json({"contract": "r5.operation-confirmation.v1", "work": binding,
                         "stage": stage, "pins": pins, "selection": selection})


def _load_operation_confirmation(work: Path, binding: str, stage: str
                                 ) -> tuple[tuple[str, ...], tuple[str, ...] | None] | None:
    folder, marker = work / stage, _operation_marker(work, stage)
    if not os.path.lexists(folder) and not os.path.lexists(marker):
        return None
    require(host.plain(folder).is_dir(), "operation dossier is not a directory")
    require(os.path.lexists(marker), "dossier exists without retained confirmation pin")
    raw = effect.read_regular(marker)
    value = json.loads(raw)
    require(isinstance(value, dict) and isinstance(value.get("pins"), list)
            and len(value["pins"]) == (2 if stage == "capture" else 1)
            and all(isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{64}", pin)
                    for pin in value["pins"]), "operation confirmation pins differ")
    selected = value.get("selection")
    require(selected is None or (stage.startswith("generation") and isinstance(selected, list)
            and bool(selected) and all(isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{64}", pin)
                                       for pin in selected)), "operation selection differs")
    pins = tuple(value["pins"])
    selection = None if selected is None else tuple(selected)
    require(raw == _operation_confirmation(binding, stage, pins, selection),
            "operation confirmation binding differs")
    return pins, selection


def _interrupted_selection(folder: Path, window: range, requests: tuple[prep.PreparedRequest, ...],
                           rows: tuple[translation_factory.TranslationUncertainty, ...],
                           mandates: tuple[tuple[bytes, str], ...], measurement: Path, measurement_pin: str,
                           ) -> None:
    """Admit only an interrupted supervised generation, never a lost normal confirmation."""
    supervisor = translation_factory.supervision
    effect._directory(folder)
    raw = supervisor._read(folder / "request.json", supervisor.OUTPUT_BYTES)
    request = json.loads(raw)
    gate = host.load(folder / "job_assigned.json")
    admission = effect.read_regular(folder.parent / ("admission." + folder.name + ".json"))
    require(isinstance(request, dict) and isinstance(gate, dict)
            and admission == supervisor._canonical({"stage": folder.name, "request": prep.sha(raw), "gate": gate})
            and type(gate.get("launcher_pid")) is int and gate["launcher_pid"] > 0
            and request.get("measurement") == str(measurement) and request.get("measurement_pin") == measurement_pin
            and request.get("code") == supervisor._pins() and gate.get("mode") == "capture"
            and gate.get("helper_sha256") == request["code"]["apps/lab/r5_t2_supervision.py"],
            "interrupted generation identity differs")
    pending = tuple(i for i in window if rows[i].translation.state != "RECOVERED")
    require(bool(pending) and all(rows[i].translation.state == "UNKNOWN"
            and rows[i].evidence in ("RESERVED_ONLY", "ENTERED", "STARTED", "TRANSPORT_PRESENT")
            and rows[i].custody_verified is True for i in pending)
            and all(row.translation.state in ("UNRESERVED", "RECOVERED") for i, row in enumerate(rows)
                    if i not in window), "interrupted selection unsafe")
    selection = None if len(pending) == len(requests) else [effect.effect_digest(requests[i]) for i in pending]
    require(request.get("selection") == selection
            and request.get("contract") == ("r5.t2.generation.v1" if selection is None else "r5.t2.generation.v2")
            and request.get("effects") == [{"candidate": requests[i].digest, "mandate": mandates[i][1]}
                                          for i in pending], "interrupted effects differ")
    if effect._exists(folder / "supervision.json"):
        report = host.load(folder / "supervision.json")
        require(isinstance(report, dict) and report.get("job_closed") is True and (
                (report.get("status") == "INTERRUPTED" and report.get("errors") == ["generation interrupted"])
                or (report.get("status") == "STOPPED" and report.get("errors") == ["generation abnormal return"]
                    and type(report.get("worker_returncode")) is int and report["worker_returncode"] != 0
                    and report.get("active_processes_at_return") == 0)),
                "generation failure requires review")
    supervisor.require_job_gone(gate["job_name"])


def run_configured_pdf(
    config: DocumentPipelineConfiguration, source: bytes, vocabulary_json: bytes,
    work: Path, destination: Path, *,
    mode: Literal["start", "resume", "status"],
    execution_authorized: bool = False, one_batch: bool = False,
    restart_batch: bool = False, reconcile_only: bool = False, pause_requested: Callable[[], bool] | None = None,
    digital_layer_declared_reliable: bool,
    offline_confirmed: bool = False,
    personal_use_license_confirmed: bool,
    scientific_problems: tuple[str, ...] = (),
    observed_at: datetime | None = None,
    escalate_after_seconds: int = 3600,
    progress: Callable[[str, int, int], None] | None = None,
) -> DocumentOperationResult:
    """Trusted serial caller. Only restart_batch can authorize a new local attempt.

    Start/resume authorize the bound local work, not the product or arbitrary
    mandates. Status only observes and records uncertainty. An interrupted
    attempt is never confirmed from an observation or a regenerated pin.
    """
    _admit_configuration(config)
    require(mode in ("start", "resume", "status"), "invalid operation mode")
    require(type(one_batch) is bool and not (mode == "status" and one_batch), "invalid batch option")
    require(type(restart_batch) is bool and (not restart_batch or
            (mode == "resume" and not one_batch and not reconcile_only)), "invalid restart option")
    require(type(reconcile_only) is bool and (not reconcile_only or (mode == "resume" and not one_batch)),
            "invalid reconciliation option")
    require(pause_requested is None or (mode != "status" and callable(pause_requested)), "invalid pause callback")
    require(mode == "status" or execution_authorized is True, "operation authorization required")
    require(digital_layer_declared_reliable is True and type(offline_confirmed) is bool
            and personal_use_license_confirmed is True, "operation eligibility declarations required")
    now = datetime.now(timezone.utc) if observed_at is None else observed_at
    require(isinstance(now, datetime) and now.utcoffset() == timedelta(0)
            and type(escalate_after_seconds) is int and escalate_after_seconds >= 0,
            "invalid uncertainty observation policy")
    prep.admitted_vocabulary(vocabulary_json)
    authority = _operation_paths(config, work, destination)
    if mode != "status":
        root = work.parent if mode == "start" else host.plain(work)
        translation_factory.supervision.validate_generation_volume(root, authority / effect.AUTHORITY_NAME)
    manifest = _operation_manifest(config, source, vocabulary_json, work, destination, scientific_problems)
    binding = prep.sha(manifest)
    if mode == "start":
        require(not os.path.lexists(work) and not os.path.lexists(destination),
                "new operation requires fresh work and destination")
        if not os.path.lexists(authority):
            host.plain(authority.parent)
            authority.mkdir()
        effect._directory(authority)
        work.mkdir(exist_ok=False)
        effect._write_receipt(work / "operation.json", manifest)
    else:
        require(host.plain(work).is_dir()
                and effect.read_regular(work / "operation.json") == manifest, "operation subject differs")
    active = mode != "status" and not reconcile_only and not restart_batch
    paused = False

    def may_start() -> bool:
        nonlocal paused
        if active and pause_requested is not None and pause_requested():
            paused = True
        return active and not paused

    stage = "preflight"
    uncertainties: tuple[translation_factory.TranslationUncertainty, ...] = ()
    observations: tuple[translation_factory.RecoveredTranslation, ...] = ()
    observation_args: tuple[DocumentTranslationConfiguration, PreparedDocument, bytes, Path,
                            str, tuple[tuple[bytes, str], ...]] | None = None

    coverage: CoverageReport | None = None

    starts: dict[str, float] = {}
    progress_failed = False

    def notify() -> None:
        # The only source of counts is the same authority used for recovery.
        nonlocal progress, progress_failed
        starts.setdefault(stage, time.monotonic())
        if progress is not None:
            try:
                progress(stage, sum(u.translation.state == "RECOVERED" for u in uncertainties),
                         len(uncertainties))
            except Exception:
                # A failed display must not interrupt custody or cause a retry.
                progress_failed = True
                progress = None

    def result(state: OperationState, compiled: CompiledDocument | None = None, *,
               reason: str = "") -> DocumentOperationResult:
        if paused and not reason and state in ("READY", "NOT_STARTED"):
            reason = "pause requested"
        ends = [*starts.values()][1:] + [time.monotonic()]
        times = tuple((key, end - starts[key]) for key, end in zip(starts, ends, strict=True))
        return DocumentOperationResult(stage, state, uncertainties, compiled, reason, observations,
                                       coverage=coverage, stage_seconds=times, progress_failed=progress_failed)

    def retain(name: str, pins: tuple[str, ...], selection: tuple[str, ...] | None = None) -> None:
        effect._write_receipt(_operation_marker(work, name),
                              _operation_confirmation(binding, name, pins, selection))

    generation_files = {item.name for item in work.iterdir() if item.name.startswith("generation")}

    def present(name: str) -> bool:
        return (os.path.lexists(work / name) or os.path.lexists(_operation_marker(work, name))
                or (name == "generation" and bool(generation_files)))

    def fresh(name: str) -> bool:
        # Do not restart an upstream stage if a downstream dossier survives.
        require(not any(present(n) for n in _STAGES[_STAGES.index(name) + 1:]),
                "later dossier exists without predecessor")
        require(not os.path.lexists(destination), "destination exists before confirmed compilation")
        return may_start()

    def record() -> tuple[translation_factory.TranslationUncertainty, ...]:
        assert observation_args is not None
        return translation_factory.record_native_uncertainties(
            *observation_args, observed_at=(datetime.now(timezone.utc) if observed_at is None else now),
            escalate_after_seconds=escalate_after_seconds)

    try:
        notify()
        preflight = work / "preflight"
        existing = _load_operation_confirmation(work, binding, stage)
        if existing is None:
            if not fresh(stage):
                return result("READY")
            preflight_pin = preflight_mineru(config.extraction.resources, source, preflight,
                                              digital_layer_declared_reliable=True)
            require(host.sha(preflight / "r5_native_summary.json") == preflight_pin, "preflight changed")
            retain(stage, (preflight_pin,))
        else:
            preflight_pin = existing[0][0]
            require(host.sha(preflight / "r5_native_summary.json") == preflight_pin, "preflight changed")

        stage = "capture"
        notify()
        capture = work / stage
        aggregate = capture / "r5_native_summary.json"
        case = capture / "document"
        existing = _load_operation_confirmation(work, binding, stage)
        if existing is None:
            if not fresh(stage):
                return result("READY")
            document = prepare_configured_pdf(
                config, source, invocation=MinerUInvocation(capture, preflight, preflight_pin,
                                                            True, False, True, True),
                scientific_problems=scientific_problems)
            receipt_pin, aggregate_pin = document.evidence.receipt.sha256, host.sha(aggregate)
            require(prepare_capture_document(
                case, source, aggregate, expected_receipt_sha256=receipt_pin,
                expected_aggregate_sha256=aggregate_pin, scientific_problems=scientific_problems
            ) == document, "capture changed after normal return")
            retain(stage, (receipt_pin, aggregate_pin))
        else:
            receipt_pin, aggregate_pin = existing[0]
            document = prepare_capture_document(
                case, source, aggregate, expected_receipt_sha256=receipt_pin,
                expected_aggregate_sha256=aggregate_pin, scientific_problems=scientific_problems)
        # Derived after confirmation on both paths. Never change the plan,
        # measurement mandate, retained pins or authority when inspecting.
        try:
            coverage = inspect_capture(document.evidence)
        except _COVERAGE_ERRORS as exc:
            coverage = CoverageReport("FAILED")
            # A read-only status must still expose existing uncertainty/delivery.
            if active:
                raise RuntimeError("[R5-COV-009] capture inspection failed") from exc
        _validate_inputs(config, document)

        stage = "measurement"
        notify()
        measurement = work / stage
        existing = _load_operation_confirmation(work, binding, stage)
        if existing is None:
            if not fresh(stage):
                return result("READY")
            request = translation_factory.supervision.measurement_request(
                document, vocabulary_json, config.translation.resources)
            mandate = translation_factory.supervision._canonical({
                "contract": "r5.t2.measurement-mandate.v2",
                "request": prep.sha(translation_factory.supervision._canonical(request)),
                "local_processing": True, "personal_use_license_confirmed": True,
                "vocabulary_only_authorized": True, "generation_authorized": False})
            # This invocation already validated the immutable capture above, before the mandate.
            measured = translation_factory.measure_native_document(
                config.translation, document, vocabulary_json, measurement, mandate, prep.sha(mandate))
            measurement_pin = host.sha(measurement / "supervision.json")
            require(translation_factory._admit_native_measurements(
                config.translation, document, vocabulary_json, measurement, measurement_pin
            ) == measured, "measurement changed after normal return")
            retain(stage, (measurement_pin,))
        else:
            measurement_pin = existing[0][0]
            measured = translation_factory._admit_native_measurements(
                config.translation, document, vocabulary_json, measurement, measurement_pin)

        stage = "generation"
        notify()
        requests = effect.authority_requests(document, measured, vocabulary_json)
        require(bool(requests), "no admitted translation objectives")
        size = len(requests)
        windows = {("generation" if w.start == 0 else f"generation.{w.start:06d}"): w
                   for w in _plan_generation(document, measured)}
        # Each replacement uses a distinct dossier and a new per-effect mandate.
        originals = windows
        windows = {}
        numbering: dict[str, tuple[str, int]] = {}
        known = set(originals)
        for stem, window in originals.items():
            number = 0
            name = stem
            while name in generation_files and f"{stem}.r{number+1}" in generation_files:
                require(name + ".confirmed.json" not in generation_files
                        and name + ".not-started.json" not in generation_files, "superseded closure")
                number += 1
                name = f"{stem}.r{number}"
                known.add(name)
            windows[name] = window
            numbering[name] = stem, number
        require(generation_files <= {name + suffix for name in known
                                     for suffix in ("", ".confirmed.json", ".not-started.json")},
                "unknown generation dossier")
        ordinary = tuple((raw, prep.sha(raw)) for raw in
                         (effect._json(effect.mandate_fields(r)) for r in requests))
        attempts = list(ordinary)
        for name, window in windows.items():
            stem, number = numbering[name]
            if number:
                for i in window:
                    folder = effect._location(requests[i])
                    if folder.name.startswith("restart."):
                        raw = effect.restart_mandate(requests[i], binding, number)
                        require(folder.name == f"restart.{number}" and effect.read_regular(folder / "mandate.json") == raw,
                                "replacement identity differs")
                        attempts[i] = raw, prep.sha(raw)
        retries: dict[str, tuple[str, ...] | None] = {}

        def admit_no_start(name: str, window: range) -> None:
            marker = name + ".not-started.json"
            raw = effect.read_regular(work / marker)
            value = json.loads(raw)
            require(isinstance(value, dict) and isinstance(value.get("pins"), list)
                    and all(isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{64}", pin)
                            for pin in value["pins"]), "no-start pins differ")
            selected = value.get("selection")
            require(selected is None or (isinstance(selected, list)
                    and all(isinstance(item, str) for item in selected)), "no-start selection differs")
            selection = None if selected is None else tuple(selected)
            indices = effect._selected_indices(requests, selection)
            pins = tuple(value["pins"])
            require(all(i in window for i in indices) and len(pins) == len(indices)
                    and raw == _operation_confirmation(binding, name + ".not-started", pins, selection),
                    "no-start binding differs")
            retries[name] = selection
            for i, pin in zip(indices, pins, strict=True):
                effect._first_closure(requests[i], pin)
                require(effect.read_regular(effect._location(requests[i]) / "mandate.json") == ordinary[i][0],
                        "no-start initial mandate differs")
                mandate = effect._json(effect.retake_mandate_fields(requests[i], pin))
                attempts[i] = (mandate, prep.sha(mandate))

        # Read prior pre-Job closures before observing any retaken effect.
        for name, window in windows.items():
            if name + ".not-started.json" in generation_files:
                admit_no_start(name, window)

        mandates = tuple(attempts)
        observation_args = (config.translation, document, vocabulary_json, measurement, measurement_pin, mandates)
        uncertainties = record()
        notify()
        generated = False
        last_present = max((window.start for name, window in windows.items()
                            if name in generation_files or name in retries
                            or name + ".confirmed.json" in generation_files), default=-1)
        for name, window in windows.items():
            generation = work / name
            batch = window if len(windows) > 1 else None
            interrupted = (name in generation_files and name + ".confirmed.json" not in generation_files
                           and effect._exists(work / ("admission." + name + ".json")))
            retrying = name in retries
            if interrupted:
                require(not retrying and last_present == window.start, "unexpected interrupted dossier")
                _interrupted_selection(generation, window, requests, uncertainties, mandates,
                                       measurement, measurement_pin)
                if not restart_batch or generated:
                    return result("UNKNOWN", reason="interrupted batch")
                active = True
                existing = None
            else:
                existing = _load_operation_confirmation(work, binding, name)
            states = tuple(uncertainties[i].translation.state for i in window)
            if existing is not None:
                generation_pin, selection = existing[0][0], existing[1]
                indices = effect._selected_indices(requests, selection)
                require(all(i in window for i in indices) and (not retrying or retries[name] == selection),
                        "generation selection differs")
                require(host.sha(generation / "supervision.json") == generation_pin, "generation closure changed")
                if mode != "status" and not restart_batch and "BLOCKED" not in states and "UNKNOWN" in states:
                    translation_factory.reconcile_native_document(
                        *observation_args, generation, generation_pin, selection=selection, batch=batch)
                    uncertainties = record()
                    notify()
                    states = tuple(uncertainties[i].translation.state for i in window)
            if all(state == "RECOVERED" for state in states):
                continue
            if not interrupted and any(state in ("UNKNOWN", "BLOCKED") for state in states):
                return result("BLOCKED" if "BLOCKED" in states else "UNKNOWN",
                              reason="unresolved translation attempt")
            require(existing is None and last_present <= window.start, "later dossier exists without predecessor")
            # A missing batch marker cannot mask uncertainty in another
            # window, even on a status-only invocation.
            unresolved = {u.translation.state for u in uncertainties} & {"BLOCKED", "UNKNOWN"}
            if unresolved and not interrupted:
                return result("BLOCKED" if "BLOCKED" in unresolved else "UNKNOWN",
                              reason="unresolved translation attempt")
            pending = tuple(i for i in window if uncertainties[i].translation.state != "RECOVERED")
            if retrying:
                selection = retries[name]
                require(effect._selected_indices(requests, selection) == pending
                        and all(uncertainties[i].translation.state == "NOT_STARTED" for i in pending),
                        "no-start selection state differs")
            else:
                require(interrupted or all(uncertainties[i].translation.state == "UNRESERVED" for i in pending),
                        "no-start attempt without eligible retained proof")
                selection = None if len(pending) == size else tuple(
                    uncertainties[i].translation.effect_digest for i in pending)
            if restart_batch and not interrupted and not generated:
                return result("READY", reason="no interrupted batch")
            if not fresh(stage) or ((one_batch or restart_batch) and generated):
                if interrupted:
                    return result("UNKNOWN", reason="interrupted batch")
                return result("NOT_STARTED" if retrying else "READY")

            # No authority change on a resource pause. Live checks still run
            # during reservation, Job startup and the entire generation.
            pause = translation_factory.supervision.generation_pause(measurement)
            if pause:
                if interrupted:
                    return result("UNKNOWN", reason=pause)
                return result("NOT_STARTED" if retrying else "READY", reason=pause)

            if not may_start():
                if interrupted:
                    return result("UNKNOWN", reason="interrupted batch")
                return result("NOT_STARTED" if retrying else "READY")

            if interrupted:
                stem, number = numbering[name]
                name = f"{stem}.r{number+1}"
                generation = work / name
                require(not effect._exists(generation), "replacement dossier exists")
                for i in pending:
                    folder = effect._location(requests[i])
                    raw = effect.restart_mandate(requests[i], binding, number+1)
                    marker = folder / "restart.json"
                    if not effect._exists(marker):
                        effect._write_receipt(marker, raw)
                    require(effect.read_regular(marker) == raw, "replacement admission differs")
                    attempts[i] = raw, prep.sha(raw)
                mandates = tuple(attempts)
                observation_args = (*observation_args[:-1], mandates)

            def retain_no_start(pins: tuple[str, ...]) -> None:
                effect._write_receipt(work / (name + ".not-started.json"),
                    _operation_confirmation(binding, name + ".not-started", pins, selection))

            try:
                translation_factory.translate_native_document(
                    *observation_args, generation, selection=selection, batch=batch,
                    on_closed=lambda pin: retain(name, (pin,), selection),
                    cancel=pause_requested,
                    on_not_started=None if retrying or interrupted else retain_no_start)
            except translation_factory.supervision.BatchInterrupted:
                uncertainties = record()
                _interrupted_selection(generation, window, requests, uncertainties, mandates,
                                       measurement, measurement_pin)
                return result("UNKNOWN", reason="interrupted batch")
            except translation_factory.GenerationNotStarted as exc:
                if not retrying:
                    # Re-admit the positive proof before reporting a resumable attempt.
                    admit_no_start(name, window)
                    require(retries[name] == selection, "no-start selection changed")
                    mandates = tuple(attempts)
                    observation_args = (*observation_args[:-1], mandates)
                uncertainties = record()
                require(all(uncertainties[i].translation.state == "NOT_STARTED" for i in pending),
                        "no-start proof not fully admitted")
                return result("NOT_STARTED", reason=str(exc))
            generated = True
            if restart_batch:
                active = False
            uncertainties = record()
            notify()
            require(all(uncertainties[i].translation.state == "RECOVERED" for i in window),
                    "batch not fully confirmed")
        require(all(u.translation.state == "RECOVERED" for u in uncertainties),
                "translation not fully confirmed")

        stage = "compilation"
        notify()
        composition = compose_configured_pdf(config, document, vocabulary_json, measurement,
                                             measurement_pin, mandates)
        workspace = work / stage
        existing = _load_operation_confirmation(work, binding, stage)
        if existing is None:
            if not fresh(stage):
                return result("READY")
            compiled = compile_configured_pdf(config, composition, composition.composition_digest,
                                               workspace, execution_authorized=True)
            compilation_pin = host.sha(workspace / "supervision.json")
            require(recover_compiled_document(composition, composition.composition_digest,
                                              workspace, compilation_pin) == compiled,
                    "compilation changed after normal return")
            retain(stage, (compilation_pin,))
        else:
            compilation_pin = existing[0][0]
            compiled = recover_compiled_document(composition, composition.composition_digest,
                                                  workspace, compilation_pin)
        stage = "delivery"
        notify()
        if may_start():
            delivered = publish_compiled_document(composition, composition.composition_digest,
                                                  workspace, compilation_pin, destination)
            return result("DELIVERED", delivered)
        if os.path.lexists(destination):
            raw = effect.read_regular(destination)
            require(prep.sha(raw) == compiled.artifact.sha256 and len(raw) == compiled.artifact.size,
                    "PDF destination differs")
            delivered = replace(compiled, artifact=replace(compiled.artifact, pdf=destination))
            return result("DELIVERED", delivered)
        return result("READY", compiled)
    except _OPERATION_ERRORS as exc:
        reason = str(exc)
        if observation_args is not None:
            try:
                uncertainties = record()
            except _OPERATION_ERRORS as observation_error:
                reason += "; uncertainty record: " + str(observation_error)
                try:
                    observations = translation_factory.recover_native_document(*observation_args)
                except _OPERATION_ERRORS as recovery_error:
                    reason += "; observation: " + str(recovery_error)
        return result("BLOCKED", reason=reason)
