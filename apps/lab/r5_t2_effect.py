"""Development-only durable, one-effect custody for an already admitted T2 request.

Cooperative local host/process-crash model. A trusted shell verifies physical
closure; these functions do not make a JSON assertion proof of that closure.
No deletion, reset, alternative output directory or automatic replay.
"""
from collections.abc import Callable
from dataclasses import dataclass, replace
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from apps.lab.r5_t2_preparation import (
    PreparedRequest, measured_objectives, recompose, prepare_document_requests, sha, profile_digest,
)
from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import RestoredUnit, identity, require
from infra.adapters.index_translate_unit import PreparedObjective, restore_objective
from infra.adapters.mineru_capture import read_regular
from infra.adapters.r5_t2_transport import parse_response, send_once

ROOT_NAME = "investigacion_traductor_extractor"
AUTHORITY_NAME = "pprof_r5_t2_effect_authority_v1"
MODEL_NAME = "Index-Translate-9B.Q8_0.gguf"


def _json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      allow_nan=False).encode("utf-8")


def _write(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _write_receipt(path: Path, data: bytes) -> None:
    """Publish one complete receipt without replacing an existing name."""
    with TemporaryDirectory(prefix=".receipt-", dir=path.parent) as staging:
        temporary = Path(staging) / path.name
        _write(temporary, data)
        os.link(temporary, path)


def _directory(path: Path) -> None:
    # read_regular's same no-reparse contract, extended to a directory.
    import stat

    for item in (path, *path.parents):
        info = item.lstat()
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & 0x400, "reparse authority path")
    require(path.is_dir(), "authority is not a directory")


def effect_digest(request: PreparedRequest) -> str:
    # Not keyed by authorization or tokenization receipt: no second attempt
    # for the same objective/profile/effective request under another mandate.
    return identity({"contract": "r5.t2.effect.v1", "objective": request.objective_digest,
                     "profile": request.profile_digest, "request": request.request_sha256})


def mandate_fields(request: PreparedRequest) -> dict[str, object]:
    return {"contract": "r5.t2.owner-mandate.v1", "root": ROOT_NAME,
            "effect": effect_digest(request), "candidate": request.digest,
            "objective": request.objective_digest, "profile": request.profile_digest,
            "request": request.request_sha256, "prompt": request.prompt_sha256,
            "tokenization": request.tokenization_sha256, "max_attempts": 1}


def retake_mandate_fields(request: PreparedRequest, previous_closure_sha256: str) -> dict[str, object]:
    require(re.fullmatch(r"[0-9a-f]{64}", previous_closure_sha256) is not None, "closure pin differs")
    return {**mandate_fields(request), "contract": "r5.t2.owner-retake-mandate.v1",
            "previous_closure_sha256": previous_closure_sha256}


def restart_mandate(request: PreparedRequest, operation: str, number: int) -> bytes:
    require(isinstance(operation, str) and re.fullmatch("[0-9a-f]{64}", operation) is not None
            and type(number) is int and number > 0, "invalid replacement identity")
    return _json({**mandate_fields(request), "contract": "r5.t2.batch-restart.v1",
                  "operation": operation, "number": number})


def _validate(request: PreparedRequest, mandate: bytes, expected_mandate_sha: str,
              *, allow_retake: bool = False) -> str | None:
    require(request.profile_digest == profile_digest(), "profile differs")
    require(sha(mandate) == expected_mandate_sha, "mandate pin differs")
    value = json.loads(mandate)
    expected = mandate_fields(request)
    previous = None
    if isinstance(value, dict) and value.get("contract") == "r5.t2.batch-restart.v1":
        require(mandate == restart_mandate(request, value["operation"], value["number"]),
                "replacement mandate differs")
        return None
    if allow_retake and isinstance(value, dict) and value.get("contract") == "r5.t2.owner-retake-mandate.v1":
        previous = value.get("previous_closure_sha256")
        if not isinstance(previous, str):
            raise ValueError("closure pin differs")
        expected = retake_mandate_fields(request, previous)
    require(isinstance(value, dict) and value == expected
            and type(value["max_attempts"]) is int, "mandate binding differs")
    # The trusted caller supplies the independently approved mandate pin and
    # a PreparedRequest from prepare_request, not an arbitrary deserialized DTO.
    return previous


def _root(request: PreparedRequest) -> Path:
    return Path.home().absolute() / ROOT_NAME / AUTHORITY_NAME / effect_digest(request)


def _location(request: PreparedRequest) -> Path:
    root = current = _root(request)
    if not _exists(root):
        return root
    number = 1
    while _exists(root / f"restart.{number}"):
        _directory(current)
        require(not _exists(current / "receipt.json") and not _exists(current / "retake"),
                "replacement conflicts with prior authority")
        current = root / f"restart.{number}"
        number += 1
    return current


def _reservation_path(request: PreparedRequest, mandate: bytes) -> Path:
    current = _location(request)
    value = json.loads(mandate)
    if value["contract"] != "r5.t2.batch-restart.v1":
        return current
    number = value["number"]
    root = _root(request)
    prior = root if number == 1 else root / f"restart.{number-1}"
    require(current == prior and not _exists(current / "receipt.json") and not _exists(current / "retake"),
            "replacement predecessor differs")
    _directory(prior)
    require(read_regular(prior / "restart.json") == mandate, "replacement not admitted")
    return root / f"restart.{number}"


def _binding(request: PreparedRequest, mandate: bytes) -> dict[str, str]:
    return {"effect": effect_digest(request), "candidate": request.digest,
            "mandate": sha(mandate), "request": request.request_sha256}


@dataclass(frozen=True, slots=True)
class ReservedEffect:
    request: PreparedRequest
    mandate: bytes
    directory: Path


def reserve(request: PreparedRequest, mandate: bytes, expected_mandate_sha: str) -> ReservedEffect:
    """Reserve even before server startup; any partial reservation blocks replay."""
    _validate(request, mandate, expected_mandate_sha)
    _require_json(request)
    folder = _reservation_path(request, mandate)
    _directory(folder.parent.parent)
    folder.parent.mkdir(exist_ok=True)
    _directory(folder.parent)
    folder.mkdir(exist_ok=False)
    _write(folder / "mandate.json", mandate)
    _write(folder / "request.json", request.body)
    _write(folder / "attempt.json", _json(_attempt(request, mandate)))
    return ReservedEffect(request, mandate, folder)


def _attempt(request: PreparedRequest, mandate: bytes) -> dict[str, object]:
    return {"contract": "r5.t2.attempt.v1", **_binding(request, mandate)}


def _exists(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def _legacy_request(request: PreparedRequest) -> PreparedRequest:
    body = json.loads(request.body)
    body["stream"] = True
    return replace(request, body=json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8"))


def _authority_request(request: PreparedRequest) -> PreparedRequest:
    """An existing SSE reservation, even incomplete, still owns this objective."""
    legacy = _legacy_request(request)
    if not _exists(_location(legacy)):
        return request
    require(not _exists(_location(request)), "conflicting JSON and SSE reservations")
    return legacy


def authority_requests(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...], vocabulary_json: bytes,
    mandates: tuple[tuple[bytes, str], ...] | None = None,
) -> tuple[PreparedRequest, ...]:
    requests = prepare_document_requests(document, measurements, vocabulary_json)
    if mandates is not None:
        # Authenticate the complete set before consulting even a legacy directory.
        require(len(mandates) == len(requests), "document mandate coverage mismatch")
        for request, (raw, pin) in zip(requests, mandates, strict=True):
            require(sha(raw) == pin, "mandate pin differs")
            value = json.loads(raw)
            if isinstance(value, dict) and value.get("candidate") != request.digest:
                request = _legacy_request(request)
            _validate(request, raw, pin, allow_retake=True)
    return tuple(_authority_request(r) for r in requests)


def _require_json(request: PreparedRequest) -> None:
    require(json.loads(request.body)["stream"] is False and _authority_request(request) == request,
            "legacy SSE reservation is read-only")


def transport_path(folder: Path, request: PreparedRequest) -> Path:
    legacy = json.loads(request.body)["stream"]
    name, other = ("transport.sse", "transport.json") if legacy else ("transport.json", "transport.sse")
    require(not _exists(folder / other), "unexpected transport artifact")
    return folder / name


def _no_effect_artifacts(folder: Path) -> None:
    require(not any(_exists(folder / name) for name in ("STARTED.json", "transport.sse", "transport.json", "receipt.json")),
            "effect artifacts contradict NOT_STARTED")


def _closure(request: PreparedRequest, mandate: bytes, proof: bytes, pin: str) -> int:
    require(sha(proof) == pin, "closure pin differs")
    value = json.loads(proof)
    if not isinstance(value, dict):
        raise ValueError("invalid pre-Job closure")
    available, required = value.get("available_ram"), value.get("required_ram")
    if type(available) is not int or type(required) is not int:
        raise ValueError("invalid pre-Job RAM evidence")
    expected = {"state": "NOT_STARTED", "phase": "PRE_JOB", "cause": "RAM guard",
                "job_created": False, "worker_launch_attempted": False,
                "available_ram": available, "required_ram": required, **_binding(request, mandate)}
    # Canonical bytes reject duplicate keys, ambiguous types and extra fields.
    require(proof == _json(expected) and 0 < available < required, "invalid pre-Job closure")
    return required


def _first_closure(request: PreparedRequest, pin: str) -> int:
    folder = _location(request)
    _directory(folder)
    first_mandate = read_regular(folder / "mandate.json")
    _validate(request, first_mandate, sha(first_mandate))
    require(read_regular(folder / "request.json") == request.body
            and read_regular(folder / "attempt.json") == _json(_attempt(request, first_mandate)),
            "first attempt custody differs")
    proof = read_regular(folder / "ENTRY.json")
    required = _closure(request, first_mandate, proof, pin)
    _no_effect_artifacts(folder)
    return required


def retake(request: PreparedRequest, mandate: bytes, expected_mandate_sha: str,
           available_ram: int) -> ReservedEffect:
    """One explicit retake; trusted supervisor supplies current RAM evidence."""
    previous = _validate(request, mandate, expected_mandate_sha, allow_retake=True)
    if previous is None:
        raise ValueError("retake mandate required")
    _require_json(request)
    required = _first_closure(request, previous)
    require(type(available_ram) is int and available_ram >= required, "RAM guard not remediated")
    folder = _location(request) / "retake"
    folder.mkdir(exist_ok=False)
    _write(folder / "mandate.json", mandate)
    _write(folder / "request.json", request.body)
    _write(folder / "attempt.json", _json({**_attempt(request, mandate), "available_ram": available_ram}))
    return ReservedEffect(request, mandate, folder)


def _verify_files(request: PreparedRequest, mandate: bytes, folder: Path) -> bool:
    previous = _validate(request, mandate, sha(mandate), allow_retake=True)
    expected_folder = _location(request) / "retake" if previous is not None else _location(request)
    require(folder == expected_folder, "authority location differs")
    if folder.name.startswith("restart."):
        value = json.loads(mandate)
        require(value.get("contract") == "r5.t2.batch-restart.v1"
                and folder.name == f"restart.{value['number']}", "replacement attempt differs")
        prior = folder.parent if value["number"] == 1 else folder.parent / f"restart.{value['number']-1}"
        require(read_regular(prior / "restart.json") == mandate, "replacement admission differs")
    _directory(folder)
    require(read_regular(folder / "mandate.json") == mandate
            and read_regular(folder / "request.json") == request.body, "custody bytes differ")
    marker = folder / "attempt.json"
    expected = _attempt(request, mandate)
    if previous is not None:
        required = _first_closure(request, previous)
        raw = read_regular(marker)
        value = json.loads(raw)
        available = value.get("available_ram") if isinstance(value, dict) else None
        require(type(available) is int and available >= required
                and raw == _json({**expected, "available_ram": available}), "retake admission differs")
        return True
    if not _exists(marker):
        # Historical v1 confirmation/recovery only, never a new dispatch/retake.
        require(not _exists(folder / "ENTRY.json") and not _exists(folder / "retake"),
                "attempt protocol missing")
        return False
    require(read_regular(marker) == _json(expected), "attempt custody differs")
    return True


def close_not_started(reservation: ReservedEffect, proof: bytes, expected_proof_sha: str) -> None:
    """Trusted supervisor only: close from the positively observed pre-Job RAM branch."""
    request, mandate, folder = reservation.request, reservation.mandate, reservation.directory
    require(_verify_files(request, mandate, folder), "attempt protocol missing")
    _closure(request, mandate, proof, expected_proof_sha)
    _no_effect_artifacts(folder)
    # The same exclusive entry competes with dispatch; a partial write blocks both.
    _write(folder / "ENTRY.json", proof)


def _entered(request: PreparedRequest, mandate: bytes) -> bytes:
    return _json({"state": "ENTERED", **_binding(request, mandate)})


def dispatch(reservation: ReservedEffect, port: int, key: str,
             check: Callable[[], None], stop: Callable[[], None]) -> None:
    """Called only inside the authorized supervised worker after effective admission."""
    request, mandate, folder = reservation.request, reservation.mandate, reservation.directory
    require(_verify_files(request, mandate, folder), "attempt protocol missing")
    _require_json(request)
    require(not _exists(folder / "restart.json"), "attempt superseded")
    check()
    _write(folder / "ENTRY.json", _entered(request, mandate))
    _no_effect_artifacts(folder)
    _write(folder / "STARTED.json", _json({"state": "STARTED", **_binding(request, mandate)}))
    send_once(port, key, request.body, transport_path(folder, request), check, stop)


def _started(request: PreparedRequest, mandate: bytes, folder: Path) -> bytes:
    raw = read_regular(folder / "STARTED.json")
    require(raw == _json({"state": "STARTED", **_binding(request, mandate)}), "STARTED differs")
    return raw


def _model() -> str:
    return str(Path.home().absolute() / ROOT_NAME / "pprof_t2_acquisition" / MODEL_NAME)


def _observe(request: PreparedRequest, mandate: bytes, prompt: bytes, closure: dict,
             folder: Path) -> tuple[str, dict[str, object]]:
    if _verify_files(request, mandate, folder):
        require(read_regular(folder / "ENTRY.json") == _entered(request, mandate), "ENTRY differs")
    require(not _exists(folder / "restart.json"), "attempt superseded")
    started = _started(request, mandate, folder)
    require(sha(prompt) == request.prompt_sha256, "prompt differs")
    raw = read_regular(transport_path(folder, request))
    expected = {"effect": effect_digest(request), "started_sha256": sha(started),
                "transport_sha256": sha(raw), "worker_returncode": 0,
                "active_processes_at_return": 0, "active_processes_before_close": 0,
                "server_stopped": True, "job_closed": True, "errors": [], "http_status": 200}
    require(closure == expected
            and all(type(closure[k]) is type(v) for k, v in expected.items()),
            "supervision closure mismatch")
    text = parse_response(raw, request.body, prompt, _model())
    receipt = {"contract": "r5.t2.confirmed-response.v1", "state": "RESPONSE_CONFIRMED",
               **_binding(request, mandate), "started_sha256": sha(started),
               "transport_sha256": sha(raw), "closure": closure,
               "response_sha256": sha(text.encode("utf-8")),
               "scientific_admission": "NOT_EVALUATED"}
    return text, receipt


def confirm(request: PreparedRequest, mandate: bytes, expected_mandate_sha: str,
            prompt: bytes, closure: dict) -> None:
    """Trusted supervisor only, after verified physical closure and complete HTTP."""
    previous = _validate(request, mandate, expected_mandate_sha, allow_retake=True)
    folder = _location(request) / "retake" if previous is not None else _location(request)
    _, receipt = _observe(request, mandate, prompt, closure, folder)
    with (transport_path(folder, request)).open("r+b") as stream:
        os.fsync(stream.fileno())
    _write_receipt(folder / "receipt.json", _json(receipt))


def recover(request: PreparedRequest, mandate: bytes, expected_mandate_sha: str,
            prompt: bytes, objective: PreparedObjective) -> RestoredUnit:
    """Read-only recovery. Marker rejection does not revoke response confirmation."""
    previous = _validate(request, mandate, expected_mandate_sha, allow_retake=True)
    require(objective.digest == request.objective_digest, "objective differs")
    folder = _location(request) / "retake" if previous is not None else _location(request)
    _directory(folder)
    saved = read_regular(folder / "receipt.json")
    record = json.loads(saved)
    text, receipt = _observe(request, mandate, prompt, record["closure"], folder)
    require(saved == _json(receipt), "receipt differs")
    return restore_objective(objective, text, request.objective_digest)


def _verify_document_reservations(
    requests: tuple[PreparedRequest, ...], reservations: tuple[tuple[ReservedEffect, str], ...],
) -> None:
    require(len(reservations) == len(requests), "document reservation coverage mismatch")
    require(len({effect_digest(request) for request in requests}) == len(requests),
            "duplicate document effect")
    for request, (reservation, pin) in zip(requests, reservations, strict=True):
        require(reservation.request == request, "document reservation binding mismatch")
        _validate(request, reservation.mandate, pin, allow_retake=True)
        require(_verify_files(request, reservation.mandate, reservation.directory),
                "attempt protocol missing")


def _selected_indices(requests: tuple[PreparedRequest, ...],
                      selection: tuple[str, ...] | None) -> tuple[int, ...]:
    effects = tuple(effect_digest(request) for request in requests)
    require(len(set(effects)) == len(effects), "duplicate document effect")
    if selection is None:
        return tuple(range(len(requests)))
    require(type(selection) is tuple and all(type(item) is str for item in selection)
            and 0 < len(selection) < len(effects), "invalid document selection")
    selected = set(selection)
    indices = tuple(i for i, digest in enumerate(effects) if digest in selected)
    require(tuple(effects[i] for i in indices) == selection, "document selection differs")
    return indices


def _admit_selection(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, mandates: tuple[tuple[bytes, str], ...],
    selection: tuple[str, ...] | None, *, allow_selected_retake: bool = False, batch: range | None = None,
) -> tuple[tuple[PreparedRequest, ...], tuple[int, ...]]:
    requests = authority_requests(document, measurements, vocabulary_json, mandates)
    indices = _selected_indices(requests, selection)
    require(len(mandates) == len(requests), "document mandate coverage mismatch")
    if batch is not None:
        require(type(batch) is range and batch.step == 1 and 0 <= batch.start < batch.stop <= len(requests)
                and selection is not None and all(i in batch for i in indices), "invalid generation batch")
    selected = set(indices)
    previous = tuple(_validate(request, mandate, pin, allow_retake=allow_selected_retake or i not in selected)
                     for i, (request, (mandate, pin)) in enumerate(zip(requests, mandates, strict=True)))
    if selection is not None:
        objectives = measured_objectives(document, measurements)
        for i, (request, (mandate, pin)) in enumerate(zip(requests, mandates, strict=True)):
            if i in selected:
                continue
            folder = _location(request)
            # Only the untouched suffix can wait. A reservation there must
            # still be fully recoverable, just like every skipped predecessor.
            if batch is not None and i >= batch.stop and previous[i] is None and not _exists(folder):
                continue
            _directory(folder)
            require(previous[i] is not None or not _exists(folder / "retake"),
                    "selected attempt conflicts with retake")
            recover(request, mandate, pin, measurements[i][0], objectives[i])
    return requests, indices


def dispatch_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, reservations: tuple[tuple[ReservedEffect, str], ...],
    port: int, key: str, check: Callable[[], None], stop: Callable[[], None],
    *, selection: tuple[str, ...] | None = None,
) -> tuple[str, ...]:
    """Serial consumption inside one trusted, exclusively supervised worker.

    The caller establishes physical session authority, native measurement
    provenance and all effective guards. Returned hashes are observations,
    not confirmed receipts. Confirmation still requires physical closure.
    """
    stopped = False

    def stop_once() -> None:
        nonlocal stopped
        if not stopped:
            stopped = True
            stop()

    try:
        complete = authority_requests(document, measurements, vocabulary_json)
        indices = _selected_indices(complete, selection)
        requests = tuple(complete[i] for i in indices)
        # Validate even the last reservation before the first possible send.
        _verify_document_reservations(requests, reservations)
        for reservation, _ in reservations:
            require(not _exists(reservation.directory / "ENTRY.json"), "document attempt already entered or closed")
            _no_effect_artifacts(reservation.directory)

        observed: list[str] = []
        for (reservation, _), (prompt, _, _) in zip(reservations, (measurements[i] for i in indices), strict=True):
            dispatch(reservation, port, key, check, stop_once)
            request, mandate, folder = reservation.request, reservation.mandate, reservation.directory
            _started(request, mandate, folder)
            raw = read_regular(transport_path(folder, request))
            parse_response(raw, request.body, prompt, _model())
            with (transport_path(folder, request)).open("r+b") as stream:
                os.fsync(stream.fileno())
            observed.append(sha(raw))
            check()
        return tuple(observed)
    except BaseException:
        stop_once()
        raise


def confirm_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, reservations: tuple[tuple[ReservedEffect, str], ...],
    observed: tuple[str, ...], closure: dict, *, allow_existing: bool = False,
    selection: tuple[str, ...] | None = None,
) -> tuple[RestoredUnit, ...]:
    """Confirm all observations after the trusted supervisor verifies physical closure.

    Validate the entire set before writing any receipt. Atomic publication of
    each receipt is not a multi-file transaction: a failure retains the confirmed prefix.
    A restoration failure never revokes confirmation or authorizes replay.
    """
    expected = {"worker_returncode": 0, "active_processes_at_return": 0,
                "active_processes_before_close": 0, "server_stopped": True,
                "job_closed": True, "errors": []}
    require(closure == expected
            and all(type(closure[k]) is type(v) for k, v in expected.items()),
            "document supervision closure mismatch")
    complete = authority_requests(document, measurements, vocabulary_json)
    indices = _selected_indices(complete, selection)
    requests = tuple(complete[i] for i in indices)
    objectives = measured_objectives(document, measurements)
    selected_measurements = tuple(measurements[i] for i in indices)
    _verify_document_reservations(requests, reservations)
    require(len(observed) == len(requests), "document observation coverage mismatch")

    pending: list[tuple[ReservedEffect, bytes]] = []
    for (reservation, _), (prompt, _, _), transport_sha in zip(
            reservations, selected_measurements, observed, strict=True):
        request, mandate, folder = reservation.request, reservation.mandate, reservation.directory
        existing = _exists(folder / "receipt.json")
        require(not existing or allow_existing, "document receipt already exists")
        started = _started(request, mandate, folder)
        per_effect = {**closure, "effect": effect_digest(request),
                      "started_sha256": sha(started), "transport_sha256": transport_sha,
                      "http_status": 200}
        _, receipt = _observe(request, mandate, prompt, per_effect, folder)
        receipt_bytes = _json(receipt)
        if existing:
            require(read_regular(folder / "receipt.json") == receipt_bytes,
                    "existing receipt conflicts with generation")
        else:
            pending.append((reservation, receipt_bytes))

    for reservation, _ in pending:
        with (transport_path(reservation.directory, reservation.request)).open("r+b") as stream:
            os.fsync(stream.fileno())
    for reservation, receipt_bytes in pending:
        _write_receipt(reservation.directory / "receipt.json", receipt_bytes)

    confirmed = tuple(recover(reservation.request, reservation.mandate, pin, prompt, objective)
                 for (reservation, pin), (prompt, _, _), objective in zip(
                     reservations, selected_measurements, (objectives[i] for i in indices), strict=True))
    return confirmed if selection is not None else recompose(document, measurements, confirmed)


def reserve_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, mandates: tuple[tuple[bytes, str], ...],
    *, selection: tuple[str, ...] | None = None, available_ram: int | None = None,
    batch: range | None = None,
) -> tuple[tuple[ReservedEffect, str], ...]:
    """Admit every mandate before reserving. Never roll back a partial reservation."""
    requests, indices = _admit_selection(
        document, measurements, vocabulary_json, mandates, selection,
        allow_selected_retake=available_ram is not None, batch=batch)
    predecessors = tuple(_validate(requests[i], *mandates[i], allow_retake=available_ram is not None)
                         for i in indices)
    for i, previous in zip(indices, predecessors, strict=True):
        request = requests[i]
        _require_json(request)
        folder = _reservation_path(request, mandates[i][0])
        _directory(folder.parent.parent)
        if _exists(folder.parent):
            _directory(folder.parent)
        if previous is None:
            require(not _exists(folder), "document effect already reserved")
        else:
            required = _first_closure(request, previous)
            require(available_ram is not None and type(available_ram) is int
                    and available_ram >= required, "RAM guard not remediated")
            require(not _exists(folder / "retake"), "document retake already reserved")
    reservations: list[tuple[ReservedEffect, str]] = []
    for i, previous in zip(indices, predecessors, strict=True):
        if previous is None:
            reservation = reserve(requests[i], *mandates[i])
        else:
            assert available_ram is not None
            reservation = retake(requests[i], *mandates[i], available_ram)
        reservations.append((reservation, mandates[i][1]))
    return tuple(reservations)


def recover_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, mandates: tuple[tuple[bytes, str], ...],
) -> tuple[RestoredUnit, ...]:
    """Recover a complete confirmed document, without reservation or dispatch."""
    requests = authority_requests(document, measurements, vocabulary_json, mandates)
    objectives = measured_objectives(document, measurements)
    require(len(mandates) == len(requests), "document mandate coverage mismatch")
    require(len({effect_digest(request) for request in requests}) == len(requests),
            "duplicate document effect")
    for request, (mandate, pin) in zip(requests, mandates, strict=True):
        _validate(request, mandate, pin, allow_retake=True)
    confirmed = tuple(recover(request, mandate, pin, prompt, objective)
                 for request, (mandate, pin), (prompt, _, _), objective in
                 zip(requests, mandates, measurements, objectives, strict=True))
    return recompose(document, measurements, confirmed)
