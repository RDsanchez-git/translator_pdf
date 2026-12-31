"""Native Windows T2 supervision; no product dispatch.

Temporary child, exact Job gate, bounded custody, independently pinned inputs.
The trusted caller approves the exact request, not just a boolean setting.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time
from typing import Any
from collections.abc import Callable

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from apps.lab import r5_t2_snapshot as snapshot
from apps.lab import r5_t2_session as session
from core.chunking.document_preparation import PreparedDocument
from infra.adapters import index_translate_runtime as runtime
from infra.adapters import index_translate_server as server
from infra.adapters import mineru_host as host
from infra.adapters.index_translate_vocabulary import NativeVocabulary

ROOT = Path(__file__).resolve().parents[2]
CODE = (
    "apps/lab/r5_t2_supervision.py", "apps/lab/r5_t2_snapshot.py",
    "apps/lab/r5_t2_preparation.py", "apps/lab/r5_t2_effect.py", "apps/lab/r5_t2_session.py",
    "apps/document_extraction.py", "core/chunking/__init__.py",
    "core/chunking/document_preparation.py", "core/chunking/protected_unit.py",
    "core/chunking/prose_math.py",
    "core/extraction/document_evidence.py", "infra/adapters/__init__.py",
    "infra/adapters/mineru_host.py", "infra/adapters/mineru_middle.py",
    "infra/adapters/mineru_capture.py", "infra/adapters/index_translate_unit.py",
    "infra/adapters/index_translate_vocabulary.py", "infra/adapters/index_translate_runtime.py",
    "infra/adapters/index_translate_server.py", "infra/adapters/r5_t2_transport.py",
)
LIMIT = 870
OUTPUT_BYTES = 8 * host.MIB
SUMMARY_BYTES = host.MIB
VOCAB_BYTES = 8 * host.MIB


def _pins() -> dict[str, str]:
    return {p: host.sha(ROOT / p) for p in CODE}


def _canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


# Exact producer admitted by PR117, not a general version compatibility rule.
_PR117_CODE_SHA256 = "8ef511b9665b8d6e971fe424b8a2c4c4263f58ee81b8f65bdfe7dcda319b5b78"


_PR132_CODE_SHA256 = "e6351ae5f64e2fc6c5b3bd696a08886b2d6bbac1c754735a25dfb73e03e77201"


def _closed_request(raw: bytes, expected: dict[str, Any]) -> dict[str, Any]:
    if raw == _canonical(expected):
        return expected
    host.require(expected.get("contract") != "r5.t2.generation.v2", "closed producer code differs")
    saved = prep._read_object(raw, prep.sha(raw))
    code = saved.get("code")
    # The PR117 inventory predates the prose grammar. Its exact digest is still mandatory.
    host.require(isinstance(code, dict) and (
        (set(code) == set(CODE) and prep.sha(_canonical(code)) == _PR132_CODE_SHA256)
        or (set(code) == set(CODE) - {"core/chunking/prose_math.py"}
            and prep.sha(_canonical(code)) == _PR117_CODE_SHA256)),
                 "closed producer code differs")
    admitted = {**expected, "code": code}
    host.require(raw == _canonical(admitted), "closed request differs")
    return admitted


def _read(path: Path, limit: int) -> bytes:
    host.require(host.plain(path).is_file() and path.stat().st_size <= limit,
                 "measurement file bound")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    host.require(len(raw) <= limit, "measurement file bound")
    return raw


def _resources(request: dict[str, Any]) -> runtime.IndexTranslateResources:
    return runtime.IndexTranslateResources(Path(request["binroot"]), Path(request["model"]),
                                           Path(request["runtime_manifest"]))


def measurement_request(document: PreparedDocument, vocabulary: bytes,
                        resources: runtime.IndexTranslateResources) -> dict[str, Any]:
    """Pure binding of approved data to the selected interpreter and code."""
    host.require(len(vocabulary) <= VOCAB_BYTES, "vocabulary size bound")
    prep.admitted_vocabulary(vocabulary)
    raw, pin = snapshot.encode_document(document)
    return {"contract": "r5.t2.measurement.v1", "profile": prep.profile_digest(),
            "plan": document.reference_sha256, "snapshot_sha256": pin,
            "snapshot_bytes": len(raw), "vocabulary_sha256": prep.sha(vocabulary),
            "vocabulary_bytes": len(vocabulary), "binroot": str(resources.binroot),
            "model": str(resources.model), "runtime_manifest": str(resources.runtime_manifest),
            "python": str(Path(sys.executable).absolute()), "code": _pins()}


def _admit_mandate(request: dict[str, Any], mandate: bytes, pin: str, *, closed: bool = False) -> None:
    common = {"request": prep.sha(_canonical(request)), "personal_use_license_confirmed": True,
              "vocabulary_only_authorized": True, "generation_authorized": False}
    current = _canonical({**common, "contract": "r5.t2.measurement-mandate.v2",
                          "local_processing": True})
    legacy = _canonical({**common, "contract": "r5.t2.measurement-mandate.v1",
                         "offline_confirmed": True})
    host.require(prep.sha(mandate) == pin and (mandate == current or (closed and mandate == legacy)),
                 "measurement mandate differs")


def _require_memory(stage: str, ram: int, commit: int) -> None:
    host.require(ram >= 6 * host.GIB + 128 * host.MIB, stage + " RAM reserve guard")
    host.require(commit >= 512 * host.MIB, stage + " commit guard")


def _guard(folder: Path, request: dict[str, Any], report: dict[str, Any], start: float) -> None:
    ram, commit = host.memory()
    disk = shutil.disk_usage(folder).free
    used = 0
    for p in folder.rglob("*"):
        try:
            info = p.lstat()
        except FileNotFoundError:
            continue
        host.require(not stat.S_ISLNK(info.st_mode)
                     and not getattr(info, "st_file_attributes", 0) & 0x400,
                     "measurement reparse")
        if stat.S_ISREG(info.st_mode):
            used += info.st_size
    total = request["snapshot_bytes"] + request["vocabulary_bytes"] + OUTPUT_BYTES
    host.require(used <= total, "measurement workspace guard")
    _require_memory("measurement", ram, commit)
    host.require(disk >= 10 * host.GIB + 128 * host.MIB + total - used + SUMMARY_BYTES,
                 "measurement disk guard")
    host.require(time.monotonic() - start < LIMIT, "measurement preventive deadline")
    for k, v in (("min_ram", ram), ("min_commit", commit), ("min_disk", disk)):
        report[k] = min(report.get(k, v), v)
    report["max_workspace"] = max(report.get("max_workspace", 0), used)


def _inputs(folder: Path, request: dict[str, Any], *, closed: bool = False) -> tuple[PreparedDocument, bytes]:
    raw = _read(folder / "document.json", snapshot.MAX_SNAPSHOT_BYTES)
    vocabulary = _read(folder / "vocabulary.json", VOCAB_BYTES)
    document = snapshot.decode_document(raw, request["snapshot_sha256"])
    expected = measurement_request(document, vocabulary, _resources(request))
    if closed:
        _closed_request(_canonical(request), expected)
    else:
        host.require(expected == request, "measurement input binding differs")
    return document, vocabulary


def _worker(folder: Path, job_name: str, request_pin: str, mandate_pin: str) -> None:
    host.require_host()
    host.plain(folder)
    gate_path = folder / "job_assigned.json"
    tick = time.monotonic()
    while not gate_path.is_file():
        host.require(time.monotonic() - tick < 30, "measurement gate absent")
        time.sleep(.1)
    proof = host.gate_proof(host.load(gate_path), job_name, host.sha(Path(__file__).resolve()),
                           "probe", host.in_exact_job)
    raw = _read(folder / "request.json", OUTPUT_BYTES)
    request = prep._read_object(raw, request_pin)
    _admit_mandate(request, _read(folder / "mandate.json", OUTPUT_BYTES), mandate_pin)
    host.dump(folder / "job_membership.json", proof)
    document, vocabulary = _inputs(folder, request)
    resources = _resources(request)
    report: dict[str, Any] = {}

    def check() -> None:
        host.require(host.in_exact_job(job_name), "measurement lost Job")
        _guard(folder, request, report, tick)

    check()
    runtime.verify_resources(resources, check)
    host.require(host.memory()[0] >= server.RAM_INITIAL, "initial vocabulary RAM guard")
    server.no_other_engines(report)
    rows: list[dict[str, str]] = []

    def record(i: int, prompt: bytes, data: bytes, pin: str) -> None:
        prefix = f"{i:06d}"
        effect._write(folder / (prefix + ".prompt"), prompt)
        effect._write(folder / (prefix + ".json"), data)
        rows.append({"prompt": prep.sha(prompt), "record": pin})
        check()

    host.dump(folder / "vocabulary_started.json", {"vocab_only": True})
    with NativeVocabulary(resources.binroot, resources.model, check) as native:
        measured = prep.measure_document(document, vocabulary, native.tokenize, record)
    check()
    prep.prepare_document_requests(document, measured, vocabulary)
    host.dump(folder / "worker_result.json", {"request": request_pin, "mandate": mandate_pin,
              "vocab_only": True, "vocabulary_released": True, "rows": rows, "guard": report})


def _measurements(folder: Path, document: PreparedDocument, vocabulary: bytes,
                  request_pin: str, mandate_pin: str, *, closed: bool = False) -> tuple[tuple[bytes, bytes, str], ...]:
    result = host.load(folder / "worker_result.json")
    host.require(result["request"] == request_pin and result["mandate"] == mandate_pin
                 and result["vocab_only"] is True and result["vocabulary_released"] is True,
                 "measurement worker result differs")
    roots = len(prep.prepare_document_objectives(document))
    rows = result["rows"]
    host.require(isinstance(rows, list) and roots <= len(rows) <= roots * prep.MAX_PARTS,
                 "measurement coverage differs")
    count = len(rows)
    measured: list[tuple[bytes, bytes, str]] = []
    for i, row in enumerate(rows, 1):
        prefix = f"{i:06d}"
        prompt = _read(folder / (prefix + ".prompt"), 8192)
        record = _read(folder / (prefix + ".json"), OUTPUT_BYTES)
        host.require(row == {"prompt": prep.sha(prompt), "record": prep.sha(record)},
                     "measurement artifact pin differs")
        measured.append((prompt, record, row["record"]))
    expected = {"request.json", "mandate.json", "document.json", "vocabulary.json",
                "job_assigned.json", "job_membership.json", "vocabulary_started.json",
                "worker_result.json", "worker.log"}
    expected.update(f"{i:06d}.{suffix}" for i in range(1, count + 1) for suffix in ("prompt", "json"))
    actual = {p.name for p in folder.iterdir()}
    host.require(actual == expected | {"local_temp"} | ({"supervision.json"} if closed else set()), "measurement file coverage differs")
    prep.prepare_document_requests(document, tuple(measured), vocabulary)
    return tuple(measured)


def measure_supervised(document: PreparedDocument, vocabulary: bytes,
                       resources: runtime.IndexTranslateResources, folder: Path,
                       mandate: bytes, mandate_pin: str) -> tuple[tuple[bytes, bytes, str], ...]:
    """One vocabulary-only attempt. No generation permission or automatic retry."""
    host.require_host()
    start = time.monotonic()
    request = measurement_request(document, vocabulary, resources)
    _admit_mandate(request, mandate, mandate_pin)
    host.require(folder.is_absolute() and ".." not in folder.parts, "fresh absolute workspace required")
    host.plain(folder.parent)
    for p in (resources.binroot, resources.model, resources.runtime_manifest, ROOT, Path(sys.executable)):
        host.plain(p)
        host.require(not folder.is_relative_to(p) and not p.is_relative_to(folder),
                     "measurement resource overlap")
    folder.mkdir(exist_ok=False)
    raw, pin = snapshot.encode_document(document)
    host.require(pin == request["snapshot_sha256"], "snapshot changed")
    inputs = (("request.json", _canonical(request)), ("mandate.json", mandate),
              ("document.json", raw), ("vocabulary.json", vocabulary))

    def validate(request_pin: str, mandate_pin: str) -> tuple[tuple[bytes, bytes, str], ...]:
        host.require(_inputs(folder, request) == (document, vocabulary), "measurement input changed")
        return _measurements(folder, document, vocabulary, request_pin, mandate_pin)

    result, _ = _supervise(folder, resources, request, inputs, mandate_pin, start, "probe",
                          "MEASUREMENT_COMPLETE_NO_GENERATION",
                          lambda report, tick: _guard(folder, request, report, tick), validate)
    return result


# Private subprocess protocol. A code only explains a failure, never proves
# whether an effect started. Retain the original traceback in the local log.
_WORKER_ERRORS = {
    19001: "generation RAM reserve guard", 19002: "initial memory guard",
    19003: "generation commit guard", 19004: "measurement disk guard",
    19005: "generation disk guard", 19006: "measurement workspace guard",
    19007: "generation workspace guard", 19008: "measurement preventive deadline",
    19009: "generation preventive deadline", 19010: "external network active or unknown",
    19011: "other identifiable inference engine running",
    19012: "initial vocabulary RAM guard",
    19013: "measurement RAM reserve guard", 19014: "measurement commit guard",
    19015: "RAM reserve guard", 19016: "commit guard",
}


def _run_worker(worker: Callable[[Path, str, str, str], None], args: argparse.Namespace) -> None:
    try:
        worker(args.folder, args.job, args.request_pin, args.mandate_pin)
    except RuntimeError as exc:
        for code, reason in _WORKER_ERRORS.items():
            if exc.args == (reason,):
                import traceback
                traceback.print_exc()
                raise SystemExit(code) from exc
        raise


def _require_worker_closed(code: int | None, active: int, mode: str) -> None:
    stage = "measurement" if mode == "probe" else "generation"
    host.require(active == 0, stage + " descendants active")
    host.require(code == 0, _WORKER_ERRORS.get(code if code is not None else -1, stage + " abnormal return"))


class BatchInterrupted(RuntimeError):
    """The parent requested cancellation before accepting any closure."""


def require_job_gone(name: str) -> None:
    host.require(isinstance(name, str) and re.fullmatch(r"Local\\R5-extraction-[a-f0-9]{32}", name) is not None,
                 "invalid generation job")
    kernel = host._dll("kernel32")
    kernel.OpenJobObjectW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
    kernel.OpenJobObjectW.restype = ctypes.c_void_p
    handle = kernel.OpenJobObjectW(4, False, name)
    if handle:
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel.CloseHandle(handle)
        raise RuntimeError("generation job still present")
    host.require(getattr(ctypes, "get_last_error")() == 2, "generation job state unavailable")


def _supervise(folder: Path, resources: runtime.IndexTranslateResources, request: dict[str, Any],
               inputs: tuple[tuple[str, bytes], ...], mandate_pin: str, start: float,
               mode: str, status: str, guard: Callable[[dict[str, Any], float], None],
               validate: Callable[[str, str], Any], extra_args: tuple[str, ...] = (),
               cancel: Callable[[], bool] | None = None,
               ) -> tuple[Any, dict[str, Any]]:
    """Shared parent lifecycle; mode-specific admission remains with caller."""
    report: dict[str, Any] = {"status": "STOPPED", "errors": [], "guard": {}}
    job: host.Job | None = None
    proc: subprocess.Popen[bytes] | None = None
    failure: BaseException | None = None
    result: Any = None
    normal = False
    try:
        guard(report["guard"], start)
        request_raw = _canonical(request)
        request_pin = prep.sha(request_raw)
        for name, data in inputs:
            effect._write(folder / name, data)
        temp = folder / "local_temp"
        temp.mkdir()
        env = server._environment(resources.binroot, temp)
        guard(report["guard"], start)
        with (folder / "worker.log").open("xb") as log:
            job = host.Job()
            proc = subprocess.Popen([request["python"], "-I", "-S", "-B", str(Path(__file__).resolve()),
                                     "--folder", str(folder), "--job", job.name,
                                     "--request-pin", request_pin, "--mandate-pin", mandate_pin, *extra_args],
                                    cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            job.assign(proc)
            gate = {"job_name": job.name, "launcher_pid": proc.pid,
                    "helper_sha256": request["code"]["apps/lab/r5_t2_supervision.py"], "mode": mode}
            host.dump(folder / "gate.tmp", gate)
            if mode == "capture" and "--generation" in extra_args:
                # Outside the sealed producer inventory. Publish before the worker can enter.
                effect._write_receipt(folder.parent / ("admission." + folder.name + ".json"),
                                      _canonical({"stage": folder.name, "request": request_pin, "gate": gate}))
            (folder / "gate.tmp").rename(folder / "job_assigned.json")
            def poll() -> None:
                guard(report["guard"], start)
                if cancel is not None and cancel():
                    raise BatchInterrupted("generation interrupted")

            host.wait_worker(proc, poll)
            report["worker_returncode"] = proc.returncode
            report["active_processes_at_return"] = job.active()
            _require_worker_closed(proc.returncode, report["active_processes_at_return"], mode)
        host.verify_proof(host.load(folder / "job_membership.json"), gate)
        host.require(host.load(folder / "job_assigned.json") == gate, "measurement gate changed")
        for name, data in inputs:
            host.require(_read(folder / name, len(data)) == data, "supervision input changed")
        host.require(request["code"] == _pins(), "supervision code changed")
        result = validate(request_pin, mandate_pin)
        guard(report["guard"], start)
        guard(report["guard"], start)
        report["log_sha256"] = host.sha(folder / "worker.log")
        report["result_sha256"] = host.sha(folder / "worker_result.json")
        report["gate_sha256"] = host.sha(folder / "job_assigned.json")
        report["proof_sha256"] = host.sha(folder / "job_membership.json")
        normal = True
    except BaseException as exc:
        failure = exc
    finally:
        host.close_worker(job, proc, report)
        normal = (normal and report.get("active_processes_before_close") == 0
                  and report.get("job_closed") is True and not report["errors"])
        if isinstance(failure, BatchInterrupted) and report.get("job_closed") and not report["errors"]:
            report["status"] = "INTERRUPTED"
        if failure is not None:
            report["errors"].append(str(failure))
        if normal:
            report["status"] = status
        host.dump(folder / "supervision.json", report)
    if isinstance(failure, BatchInterrupted):
        host.require(report["status"] == "INTERRUPTED", "generation cleanup failed")
    if failure is not None:
        raise failure
    host.require(normal, "measurement closure not verified")
    return result, report


def admit_measurement(folder: Path, pin: str, document: PreparedDocument, vocabulary: bytes,
                      resources: runtime.IndexTranslateResources
                      ) -> tuple[tuple[bytes, bytes, str], ...]:
    """Read only an independently pinned, normally closed measurement dossier."""
    host.require(folder.is_absolute(), "absolute measurement folder required")
    report = prep._read_object(_read(folder / "supervision.json", SUMMARY_BYTES), pin)
    expected = {"status": "MEASUREMENT_COMPLETE_NO_GENERATION", "worker_returncode": 0,
                "active_processes_at_return": 0, "active_processes_before_close": 0,
                "job_closed": True, "errors": []}
    host.require(all(report.get(k) == v and type(report.get(k)) is type(v)
                     for k, v in expected.items()), "measurement closure differs")
    for key, name in (("log_sha256", "worker.log"), ("result_sha256", "worker_result.json"),
                      ("gate_sha256", "job_assigned.json"), ("proof_sha256", "job_membership.json")):
        host.require(host.sha(folder / name) == report[key], "measurement custody differs")
    request_raw = _read(folder / "request.json", OUTPUT_BYTES)
    request = _closed_request(request_raw, measurement_request(document, vocabulary, resources))
    mandate = _read(folder / "mandate.json", OUTPUT_BYTES)
    mandate_pin = prep.sha(mandate)
    _admit_mandate(request, mandate, mandate_pin, closed=True)
    gate = host.load(folder / "job_assigned.json")
    host.require(gate["mode"] == "probe" and gate["helper_sha256"] == request["code"]["apps/lab/r5_t2_supervision.py"],
                 "measurement gate differs")
    host.verify_proof(host.load(folder / "job_membership.json"), gate)
    host.require(_inputs(folder, request, closed=True) == (document, vocabulary), "measurement inputs differ")
    return _measurements(folder, document, vocabulary, prep.sha(request_raw), mandate_pin,
                         closed=True)


def _generation_usage(folder: Path, roots: tuple[Path, ...]) -> int:
    used = 0
    for root in roots:
        host.plain(root)
        host.require(root.is_dir() and root.stat().st_dev == folder.stat().st_dev, "generation volume differs")
        for p in root.rglob("*"):
            try:
                info = p.lstat()
            except FileNotFoundError:
                continue
            host.require(not stat.S_ISLNK(info.st_mode)
                         and not getattr(info, "st_file_attributes", 0) & 0x400,
                         "generation reparse")
            if stat.S_ISREG(info.st_mode):
                used += info.st_size
    return used


def _generation_disk_required(used: int) -> int:
    return 10 * host.GIB + 128 * host.MIB + host.GIB - used + SUMMARY_BYTES


def generation_pause(measurement: Path) -> str:
    """Predictable shortages before a new reservation. No job, polling or retry."""
    used = _generation_usage(measurement, (measurement,))
    host.require(used <= host.GIB - SUMMARY_BYTES, "generation workspace guard")
    if shutil.disk_usage(measurement).free < _generation_disk_required(used):
        return "generation disk guard"
    ram, commit = host.memory()
    if ram < server.RAM_INITIAL:
        return "generation RAM reserve guard"
    if commit < 512 * host.MIB:
        return "generation commit guard"
    return ""


def _generation_guard(folder: Path, measurement: Path, reservations: tuple[tuple[effect.ReservedEffect, str], ...],
                      report: dict[str, Any], start: float) -> None:
    limit = host.GIB
    roots = (folder, measurement, *(r.directory for r, _ in reservations))
    used = _generation_usage(folder, roots)
    ram, commit = host.memory()
    disk = shutil.disk_usage(folder).free
    host.require(used <= limit - SUMMARY_BYTES, "generation workspace guard")
    _require_memory("generation", ram, commit)
    host.require(disk >= _generation_disk_required(used),
                 "generation disk guard")
    host.require(time.monotonic() - start < 21600, "generation preventive deadline")
    for k, v in (("min_ram", ram), ("min_commit", commit), ("min_disk", disk)):
        report[k] = min(report.get(k, v), v)
    report["max_workspace"] = max(report.get("max_workspace", 0), used)


def _generation_request(document: PreparedDocument, vocabulary: bytes,
                        resources: runtime.IndexTranslateResources, measurement: Path, pin: str,
                        reservations: tuple[tuple[effect.ReservedEffect, str], ...],
                        *, selection: tuple[str, ...] | None = None) -> dict[str, Any]:
    request = {**measurement_request(document, vocabulary, resources),
            "contract": "r5.t2.generation.v1", "measurement": str(measurement),
            "measurement_pin": pin, "effects": [
                {"candidate": r.request.digest, "mandate": p} for r, p in reservations]}
    if selection is not None:
        host.require(tuple(effect.effect_digest(r.request) for r, _ in reservations) == selection,
                     "generation selection differs")
        request.update(contract="r5.t2.generation.v2", selection=list(selection))
    return request


def _generation_worker(folder: Path, job_name: str, request_pin: str, mandate_pin: str) -> None:
    host.require_host()
    tick = time.monotonic()
    gate_path = folder / "job_assigned.json"
    while not gate_path.is_file():
        host.require(time.monotonic() - tick < 30, "generation gate absent")
        time.sleep(.1)
    proof = host.gate_proof(host.load(gate_path), job_name, host.sha(Path(__file__).resolve()),
                           "capture", host.in_exact_job)
    request = prep._read_object(_read(folder / "request.json", OUTPUT_BYTES), request_pin)
    binding = _read(folder / "mandate.json", OUTPUT_BYTES)
    host.require(prep.sha(binding) == mandate_pin and binding == _canonical(request["effects"]),
                 "generation binding differs")
    measurement = Path(request["measurement"])
    resources = _resources(request)
    raw = _read(folder / "document.json", snapshot.MAX_SNAPSHOT_BYTES)
    vocabulary = _read(folder / "vocabulary.json", VOCAB_BYTES)
    document = snapshot.decode_document(raw, request["snapshot_sha256"])
    measured = admit_measurement(measurement, request["measurement_pin"], document, vocabulary, resources)
    complete = effect.authority_requests(document, measured, vocabulary)
    selection = None
    if request["contract"] == "r5.t2.generation.v2":
        host.require(isinstance(request.get("selection"), list), "generation selection differs")
        selection = tuple(request["selection"])
    indices = effect._selected_indices(complete, selection)
    candidates = tuple(complete[i] for i in indices)
    def admitted_reservation(candidate: prep.PreparedRequest, pin: str) -> tuple[effect.ReservedEffect, str]:
        folder = effect._location(candidate)
        mandate = _read(folder / "mandate.json", OUTPUT_BYTES)
        if prep.sha(mandate) != pin:
            folder = folder / "retake"
            mandate = _read(folder / "mandate.json", OUTPUT_BYTES)
        effect._validate(candidate, mandate, pin, allow_retake=True)
        return effect.ReservedEffect(candidate, mandate, folder), pin

    reservations = tuple(admitted_reservation(c, row["mandate"])
                         for c, row in zip(candidates, request["effects"], strict=True))
    host.require(_generation_request(document, vocabulary, resources, measurement,
                                     request["measurement_pin"], reservations, selection=selection) == request,
                 "generation request differs")
    effect._verify_document_reservations(candidates, reservations)
    for reservation, pin in reservations:
        effect._validate(reservation.request, reservation.mandate, pin, allow_retake=True)
        host.require(not effect._exists(reservation.directory / "ENTRY.json"), "generation already entered")
        effect._no_effect_artifacts(reservation.directory)
    host.dump(folder / "job_membership.json", proof)
    report: dict[str, Any] = {}
    rows: list[str] = []

    def check() -> None:
        host.require(host.in_exact_job(job_name), "generation lost Job")
        _generation_guard(folder, measurement, reservations, report, tick)

    def record(i: int, data: bytes, pin: str) -> None:
        effect._write(folder / f"{i:06d}.observation.json", data)
        rows.append(pin)
        check()

    def consume(port: int, key: str, live: Callable[[], None], stop: Callable[[], None]) -> tuple[str, ...]:
        return session.dispatch_verified_document(document, measured, vocabulary, reservations,
                                                  resources.model, port, key, live, stop, record,
                                                  selection=selection)

    observed = server.run_server(resources, folder, job_name, report, check, consume)
    host.dump(folder / "worker_result.json", {"request": request_pin, "mandate": mandate_pin,
              "observations": rows, "transports": observed, "server": report})


def validate_generation_folder(folder: Path, measurement: Path, resources: runtime.IndexTranslateResources,
                               candidates: tuple[prep.PreparedRequest, ...]) -> None:
    """Reject deterministic destination errors before any reservation."""
    host.require(folder.is_absolute() and ".." not in folder.parts, "fresh absolute workspace required")
    host.require(not effect._exists(folder), "generation workspace already exists")
    host.plain(folder.parent)
    authority = Path.home().absolute() / effect.ROOT_NAME / effect.AUTHORITY_NAME
    for p in (measurement, resources.binroot, resources.model, resources.runtime_manifest, ROOT,
              Path(sys.executable), authority.parent):
        host.plain(p)
    for p in (measurement, resources.binroot, resources.model, resources.runtime_manifest, ROOT,
              Path(sys.executable), authority):
        host.require(not folder.is_relative_to(p) and not p.is_relative_to(folder), "generation resource overlap")
    host.require(all(effect._root(c).parent == authority for c in candidates),
                 "generation authority differs")
    validate_generation_volume(folder.parent, authority, measurement)


def validate_generation_volume(work_root: Path, authority: Path, measurement: Path | None = None) -> None:
    """Before creation, use the volume of the directory that will host each root."""
    volume = work_root.stat().st_dev
    root = authority.parent
    if not effect._exists(root):
        root = root.parent
    host.require(host.plain(root).is_dir() and root.stat().st_dev == volume
                 and (measurement is None or measurement.stat().st_dev == volume),
                 "generation volume differs")
    if effect._exists(authority):
        host.require(host.plain(authority).is_dir() and authority.stat().st_dev == volume,
                     "generation authority volume differs")


def _generation_outputs(
    folder: Path, document: PreparedDocument, measured: tuple[tuple[bytes, bytes, str], ...],
    vocabulary: bytes, model: Path, reservations: tuple[tuple[effect.ReservedEffect, str], ...],
    request_pin: str, binding_pin: str, *, result_pin: str | None = None,
    selection: tuple[str, ...] | None = None,
) -> tuple[tuple[tuple[bytes, str], ...], tuple[str, ...]]:
    """Validate outputs of the same worker before confirmation, live or readmitted."""
    complete = effect.authority_requests(document, measured, vocabulary)
    indices = effect._selected_indices(complete, selection)
    candidates = tuple(complete[i] for i in indices)
    effect._verify_document_reservations(candidates, reservations)
    raw_result = _read(folder / "worker_result.json", OUTPUT_BYTES)
    result = prep._read_object(raw_result, prep.sha(raw_result) if result_pin is None else result_pin)
    expected = {"request.json", "mandate.json", "document.json", "vocabulary.json",
                "job_assigned.json", "job_membership.json", "worker_result.json",
                "worker.log", "llama-server.log", "local_temp", "temp"}
    if result_pin is not None:
        expected.add("supervision.json")
    expected.update(f"{i:06d}.observation.json" for i in range(1, len(candidates) + 1))
    host.require({p.name for p in folder.iterdir()} == expected, "generation file coverage differs")
    for p in folder.iterdir():
        host.require(host.plain(p).is_dir() if p.name in ("local_temp", "temp") else host.plain(p).is_file(),
                     "generation artifact type differs")
    host.require(result["request"] == request_pin and result["mandate"] == binding_pin,
                 "generation result binding differs")
    state = result["server"]
    host.require(state["model_launch_attempted"] is True and state["server_stopped"] is True
                 and state["intentional_server_termination"] is True
                 and type(state["server_returncode"]) is int, "generation server closure differs")
    rows = result["observations"]
    host.require(isinstance(rows, list) and len(rows) == len(candidates), "generation observations differ")
    observations = tuple((_read(folder / f"{i:06d}.observation.json", OUTPUT_BYTES), pin)
                         for i, pin in enumerate(rows, 1))
    session.verify_observations(document, measured, vocabulary, model, observations, selection=selection)
    host.require(isinstance(result["transports"], list)
                 and len(result["transports"]) == len(reservations), "generation transport coverage differs")
    transports = tuple(result["transports"])
    for (reservation, _), (prompt, _, _), pin in zip(reservations, (measured[i] for i in indices), transports, strict=True):
        effect._started(reservation.request, reservation.mandate, reservation.directory)
        raw = _read(effect.transport_path(reservation.directory, reservation.request), 16 * host.MIB)
        host.require(prep.sha(raw) == pin, "generation transport pin differs")
        effect.parse_response(raw, reservation.request.body, prompt, effect._model())
    return observations, transports



def supervise_generation(resources: runtime.IndexTranslateResources, document: PreparedDocument,
                         measured: tuple[tuple[bytes, bytes, str], ...], vocabulary: bytes,
                         reservations: tuple[tuple[effect.ReservedEffect, str], ...],
                         measurement: Path, measurement_pin: str, folder: Path,
                         *, selection: tuple[str, ...] | None = None,
                         cancel: Callable[[], bool] | None = None,
                         ) -> tuple[tuple[tuple[bytes, str], ...], tuple[str, ...], dict[str, Any]]:
    """Concrete trusted supervisor; never writes a confirmed receipt."""
    host.require_host()
    start = time.monotonic()
    host.require(admit_measurement(measurement, measurement_pin, document, vocabulary, resources) == measured,
                 "generation measurement differs")
    candidates = effect.authority_requests(document, measured, vocabulary)
    indices = effect._selected_indices(candidates, selection)
    effect._verify_document_reservations(tuple(candidates[i] for i in indices), reservations)
    for reservation, pin in reservations:
        effect._validate(reservation.request, reservation.mandate, pin, allow_retake=True)
        host.require(not effect._exists(reservation.directory / "ENTRY.json"), "generation already entered")
        effect._no_effect_artifacts(reservation.directory)
    validate_generation_folder(folder, measurement, resources, candidates)
    request = _generation_request(document, vocabulary, resources, measurement, measurement_pin,
                                  reservations, selection=selection)
    binding = _canonical(request["effects"])
    raw, _ = snapshot.encode_document(document)
    inputs = (("request.json", _canonical(request)), ("mandate.json", binding),
              ("document.json", raw), ("vocabulary.json", vocabulary))
    folder.mkdir(exist_ok=False)

    def validate(request_pin: str, binding_pin: str) -> tuple[tuple[tuple[bytes, str], ...], tuple[str, ...]]:
        host.require(admit_measurement(measurement, measurement_pin, document, vocabulary, resources) == measured,
                     "generation measurement changed")
        return _generation_outputs(folder, document, measured, vocabulary, resources.model,
                                   reservations, request_pin, binding_pin, selection=selection)

    result, report = _supervise(folder, resources, request, inputs, prep.sha(binding), start, "capture",
                                "GENERATION_COMPLETE_UNCONFIRMED",
                                lambda guard, tick: _generation_guard(folder, measurement, reservations, guard, tick),
                                validate, ("--generation",), cancel=cancel)
    observations, transports = result
    closure = {k: report[k] for k in ("worker_returncode", "active_processes_at_return",
                                     "active_processes_before_close", "job_closed", "errors")}
    closure["server_stopped"] = True
    return observations, transports, closure


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--job", required=True)
    parser.add_argument("--request-pin", required=True)
    parser.add_argument("--mandate-pin", required=True)
    parser.add_argument("--generation", action="store_true")
    args = parser.parse_args()
    worker = _generation_worker if args.generation else _worker
    _run_worker(worker, args)
