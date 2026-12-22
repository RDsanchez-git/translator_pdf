"""One supervised native MinerU capture, followed by existing evidence admission.

Development boundary only; no installation, automatic retry or product dispatch.
The caller must supply a fresh output directory and a separate physical mandate.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import importlib
import json
import math
import os
import re
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

# Direct isolated-script execution in the admitted provider venv. No SDK
# import until the worker has proved membership of the exact assigned Job.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.extraction.document_evidence import ExtractionEvidence
from infra.adapters import mineru_host as host
from infra.adapters.mineru_capture import admit_capture, read_regular
from infra.adapters.mineru_middle import PROFILE, _physical_pages, _webp_png
from infra.adapters.mineru_native import capture_native

_ROOT = Path(__file__).resolve().parents[2]
_CODE = (
    "core/extraction/document_evidence.py", "infra/adapters/mineru_native.py",
    "infra/adapters/mineru_middle.py", "infra/adapters/mineru_capture.py",
    "infra/adapters/mineru_host.py", "infra/adapters/mineru_execution.py",
)


@dataclass(frozen=True, slots=True)
class MinerUConfiguration:
    venv: Path
    model_root: Path
    preventive_seconds: float

    def __post_init__(self) -> None:
        host.require(all(p.is_absolute() and ".." not in p.parts for p in (self.venv, self.model_root)),
                     "absolute provider resource paths required")
        host.require(math.isfinite(self.preventive_seconds) and self.preventive_seconds > 0,
                     "positive finite capture deadline required")


@dataclass(frozen=True, slots=True)
class MinerUInvocation:
    output: Path
    preflight: Path
    expected_preflight_sha256: str
    digital_layer_declared_reliable: bool
    offline_confirmed: bool
    personal_use_license_confirmed: bool
    execution_authorized: bool

    def __post_init__(self) -> None:
        host.require(all(p.is_absolute() and ".." not in p.parts for p in (self.output, self.preflight)),
                     "absolute invocation paths required")
        host.require(re.fullmatch(r"[0-9a-f]{64}", self.expected_preflight_sha256) is not None,
                     "valid preflight digest required")


def _pins() -> dict[str, str]:
    return {path: host.sha(_ROOT / path) for path in _CODE}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _request(config: MinerUConfiguration, source: bytes) -> dict[str, Any]:
    return {"profile": PROFILE, "pdf_options": host.PDF_OPTIONS, "venv": str(config.venv), "model_root": str(config.model_root),
            "preventive_seconds": config.preventive_seconds, "source_sha256": _digest(source),
            "source_bytes": len(source), "pages": len(_physical_pages(source)),
            "package_pins": _pins()}


def _render_assets(capture: Path) -> None:
    """Keep the SDK export intact. Only the isolated provider needs a WebP decoder."""
    seen: set[str] = set()
    total = 0
    for path in sorted((capture / "official/images").glob("*.webp")):
        data = read_regular(path)
        digest = _digest(data)
        if digest in seen:
            continue
        png = _webp_png(data)
        total += len(png)
        host.require(total <= 64 * host.MIB, "rendered asset budget exceeded")
        folder = capture / "rendered"
        folder.mkdir(exist_ok=True)
        with (folder / (digest + ".png")).open("xb") as out:
            out.write(png)
        seen.add(digest)


def _worker(folder: Path, name: str, mode: str) -> None:
    host.require_host()
    host.plain(folder)
    deadline = time.monotonic() + 30
    gate_path = folder / "job_assigned.json"
    while not gate_path.is_file():
        host.require(time.monotonic() < deadline, "Job assignment gate absent")
        time.sleep(.1)
    proof = host.gate_proof(host.load(gate_path), name, host.sha(Path(__file__).resolve()),
                           mode, host.in_exact_job)
    request = host.load(folder.parent / "request.json")
    venv = Path(request["venv"])
    model_root = Path(request["model_root"])
    host.require(Path(sys.prefix).resolve() == venv.resolve(), "unexpected worker environment")
    host.require(request["profile"] == PROFILE and request["package_pins"] == _pins()
                 and request["pdf_options"] == host.PDF_OPTIONS,
                 "worker code or profile identity mismatch")
    versions = host.check_versions(venv)
    host.dump(folder / "job_membership.json", proof)
    if mode == "probe":
        return
    host.require(mode == "capture", "invalid worker mode")
    started = time.monotonic()
    source = read_regular(folder.parent / "source.pdf")
    host.require(len(source) == request["source_bytes"] and _digest(source) == request["source_sha256"]
                 and len(_physical_pages(source)) == request["pages"], "worker source identity mismatch")
    config = {"model": {"source": "local", "base_dir": str(model_root),
                        "small_backend": "onnx", "onnx_device": "cpu",
                        "vlm": {"engine": "llama-cpp", "server_url": "", "max_concurrency": 1}},
              "llm_aided": {"features": {"title_leveling": False, "cross_page_table_cell_merge": False}}}
    host.dump(folder / "config.yaml", config)
    os.environ.update(MINERU_HOME=str(folder / "local_cache/mineru"),
                      MINERU_CONFIG=str(folder / "config.yaml"), MINERU_LLAMA_CPP_BACKEND="cpu",
                      MINERU_INTRA_OP_NUM_THREADS="6", MINERU_INTER_OP_NUM_THREADS="1")
    os.environ.update({"MINERU_" + key.upper(): str(value).lower()
                       for key, value in host.PDF_OPTIONS.items()})
    get_config = importlib.import_module("mineru.config").get_config
    parser_type = importlib.import_module("mineru.parser.mineru_parser").MinerUParser
    result_type = importlib.import_module("mineru.parser.base").ParseResult
    ort = importlib.import_module("onnxruntime")
    c = get_config()
    images = importlib.import_module("mineru.backend.analysis.pdf.images")
    pagination = importlib.import_module("mineru.parser.pagination")
    host.require(images.get_load_images_dpi() == host.PDF_OPTIONS["pdf_render_dpi"]
                 and images.get_load_images_auto_upscale() is True
                 and pagination.get_pagination_options() is None, "unexpected PDF render configuration")
    host.require(c.model.source == "local" and Path(c.model.base_dir).resolve() == model_root.resolve()
                 and c.model.small_backend == "onnx" and c.model.onnx_device == "cpu",
                 "unexpected effective model config")
    host.require(c.model.vlm.engine == "llama-cpp" and not c.model.vlm.server_url
                 and c.model.vlm.max_concurrency == 1, "unexpected VLM configuration")
    host.require(not c.llm_aided.features.title_leveling and not c.llm_aided.features.cross_page_table_cell_merge,
                 "unexpected LLM-aided config")
    providers = ort.get_available_providers()
    host.require("CPUExecutionProvider" in providers, "CPU ONNX provider unavailable")
    effective = {**host.PDF_OPTIONS, "tier": "basic", "effort": "medium", "parse_mode": "txt", "image_analysis": True,
                 "model_source": c.model.source, "model_base_dir": str(model_root),
                 "small_backend": c.model.small_backend, "onnx_device": c.model.onnx_device,
                 "vlm_engine": c.model.vlm.engine, "vlm_server_url": c.model.vlm.server_url,
                 "vlm_max_concurrency": c.model.vlm.max_concurrency,
                 "llm_aided_title_leveling": False, "llm_aided_table_merge": False,
                 "ort_intra_requested": 6, "ort_inter_requested": 1, "onnx_available_providers": providers}
    host.dump(folder / "effective_config.json", effective)
    host.dump(folder / "init_started.json", {"case": "document"})
    parser = parser_type(tier="basic", parse_mode="txt", image_analysis=True)
    try:
        host.require(parser.tier == "basic" and parser.effort == "medium"
                     and parser.parse_mode == "txt" and parser.image_analysis is True,
                     "unexpected parser profile")
        host.dump(folder / "init_returned.json", {"case": "document"})
        host.dump(folder / "parse_started.json", {"case": "document"})
    except BaseException:
        parser.close()
        raise
    capture = folder / "capture"
    capture_native(parser=parser, reader=result_type.from_json, source=source,
                   expected_sha256=request["source_sha256"], expected_pages=request["pages"],
                   output=capture)
    _render_assets(capture)
    native = host.load(capture / "native_middle.json")
    pages = len(native["pages"])
    host.dump(folder / "parse_returned.json", {"case": "document", "pages": pages, "capture_complete": True})
    artifacts = [{"path": p.relative_to(capture).as_posix(), "bytes": p.stat().st_size, "sha256": host.sha(p)}
                 for p in sorted(capture.rglob("*")) if p.is_file()]
    host.dump(capture / "worker_result.json", {
        "case": "document", "input_sha256": request["source_sha256"], "effective": effective,
        "installed_versions": versions, "pages": pages, "native_schema": native["schema"],
        "native_schema_version": native["schema_version"], "artifacts": artifacts,
        "complete": True, "quality": "NOT_EVALUATED",
        "timing": {"worker_measured_seconds": time.monotonic() - started},
        "package_pins": request["package_pins"], "helper_sha256": host.sha(Path(__file__).resolve()),
    })


def _check_worker_result(folder: Path, request: dict[str, Any], record: dict[str, Any],
                         gate: dict[str, Any], mode: str) -> str | None:
    proof = host.load(folder / "job_membership.json")
    host.verify_proof(proof, gate)
    record.update(job_membership=proof, job_membership_sha256=host.sha(folder / "job_membership.json"),
                  job_gate_sha256=host.sha(folder / "job_assigned.json"))
    markers = ("init_started.json", "parse_started.json", "parse_returned.json")
    if mode == "probe":
        host.require(not (folder / "capture").exists() and not any((folder / m).exists() for m in markers),
                     "probe unexpectedly entered capture")
        return None
    host.require(all((folder / m).is_file() for m in markers), "capture entry/return evidence missing")
    receipt_bytes = read_regular(folder / "capture/worker_result.json")
    result = json.loads(receipt_bytes)
    host.require(result["complete"] is True and result["case"] == "document"
                 and result["input_sha256"] == request["source_sha256"] and result["pages"] == request["pages"]
                 and result["package_pins"] == request["package_pins"]
                 and result["helper_sha256"] == gate["helper_sha256"]
                 and host.version_digest(result["installed_versions"]) == host.VERSIONS_SHA256,
                 "worker result identity mismatch")
    host.require(host.load(folder / "effective_config.json") == result["effective"]
                 and host.load(folder / "parse_returned.json") == {
                     "case": "document", "pages": request["pages"], "capture_complete": True}
                 and host.load(folder / "init_started.json") == {"case": "document"}
                 and host.load(folder / "parse_started.json") == {"case": "document"},
                 "worker effective configuration or markers mismatch")
    record["result"] = result
    return _digest(receipt_bytes)


def _run(config: MinerUConfiguration, request: dict[str, Any], source: bytes, output: Path,
         mode: str, *, preflight_pin: str | None = None) -> tuple[str, str | None]:
    host.require_host()
    host.require((mode == "probe" and preflight_pin is None) or
                 (mode == "capture" and preflight_pin is not None and
                  re.fullmatch(r"[0-9a-f]{64}", preflight_pin) is not None), "invalid execution mode or preflight pin")
    host.require(output.is_absolute() and ".." not in output.parts, "absolute fresh output required")
    host.plain(output.parent)
    for resource in (config.venv, config.model_root):
        host.plain(resource)
        host.require(not output.is_relative_to(resource) and not resource.is_relative_to(output),
                     "output overlaps provider resources")
    output.mkdir(exist_ok=False)
    folder = output / "document"
    folder.mkdir()
    report: dict[str, Any] = {"status": "STOPPED", "errors": [], "cases": [],
                              "request": request, "package_pins": request["package_pins"],
                              "helper_sha256": host.sha(Path(__file__).resolve()), "mode": mode,
                              "preflight_sha256": preflight_pin}
    record: dict[str, Any] = {"case": "document", "status": "STOPPED",
                              "input_sha256": request["source_sha256"], "guard": {}}
    report["cases"].append(record)
    started = time.monotonic()
    last_sample = last_net = 0.0
    guard: dict[str, Any] = {}
    report["preflight_guard"] = guard
    job: host.Job | None = None
    proc: subprocess.Popen[bytes] | None = None
    failure: BaseException | None = None
    receipt_pin: str | None = None
    cleanup: list[str] = []
    normal = False

    def precheck(force: bool = False) -> None:
        nonlocal last_sample, last_net
        now = time.monotonic()
        if force or now - last_sample >= .5:
            host.sample(output, guard, started, 270)
            last_sample = now
        if force or now - last_net >= 15:
            host.offline(guard)
            last_net = time.monotonic()
            host.sample(output, guard, started, 270)

    try:
        precheck(True)
        host.dump(output / "request.json", request)
        # Record the scope of the authorized attempt before any worker launch.
        if mode == "capture":
            host.dump(output / "invocation.json", {"request": request, "preflight_sha256": preflight_pin,
                      "digital_layer_declared_reliable": True, "offline_confirmed": True,
                      "personal_use_license_confirmed": True, "execution_authorized": True})
        with (output / "source.pdf").open("xb") as stream:
            stream.write(source)
        exe = host.plain(config.venv / "Scripts/python.exe")
        host.require(exe.is_file(), "provider interpreter missing")
        report["installed_versions"] = host.check_versions(config.venv)
        report["verified_models"] = host.verify_models(config.model_root, precheck)
        precheck(True)
        host.require(request["package_pins"] == _pins(), "provider code changed before launch")
        tick = time.monotonic()
        limit = 270 if mode == "probe" else config.preventive_seconds

        def check_case() -> None:
            if mode == "probe":
                host.require(time.monotonic() - started < 270, "preflight preventive deadline")
            host.sample(output, record["guard"], tick, limit)

        check_case()
        host.offline(record["guard"])
        check_case()
        with (folder / "worker.log").open("xb") as log:
            env = host.worker_env(folder)
            job = host.Job()
            proc = subprocess.Popen(
                [str(exe), "-I", "-B", str(Path(__file__).resolve()), "--folder", str(folder),
                 "--job-name", job.name, "--mode", mode],
                cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            )
            job.assign(proc)
            gate = {"job_name": job.name, "launcher_pid": proc.pid,
                    "helper_sha256": report["helper_sha256"], "mode": mode}
            host.dump(folder / "job_gate.tmp", gate)
            (folder / "job_gate.tmp").rename(folder / "job_assigned.json")
            host.wait_worker(proc, check_case, record["guard"])
            record["returncode"] = proc.returncode
            record["active_processes_at_return"] = job.active()
            host.require(record["active_processes_at_return"] == 0, "worker left active descendants")
            normal = True
        check_case()
        host.offline(record["guard"])
        check_case()
        host.require(proc.returncode == 0, "worker returned nonzero")
        receipt_pin = _check_worker_result(folder, request, record, gate, mode)
        host.require(request["package_pins"] == _pins()
                     and host.load(output / "request.json") == request
                     and host.sha(output / "source.pdf") == request["source_sha256"],
                     "request, source or code changed")
    except BaseException as exc:
        failure = exc
    finally:
        if job is not None:
            try:
                record["peak_job_commit_bytes"] = job.peak()
                record["active_processes_before_close"] = job.active()
            except Exception as exc:
                cleanup.append(str(exc))
            try:
                job.close()
            except Exception as exc:
                cleanup.append(str(exc))
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.kill()
                proc.wait(timeout=10)
                record["returncode"] = proc.returncode
            except Exception as exc:
                cleanup.append(str(exc))
        if cleanup:
            record["cleanup_errors"] = cleanup
        record["normal_zero_active_verified"] = (
            normal and record.get("active_processes_before_close") == 0 and not cleanup)
        for marker in ("init_started", "parse_started", "parse_returned"):
            record[marker] = (folder / (marker + ".json")).is_file()
        if (folder / "worker.log").is_file():
            try:
                record["log_sha256"] = host.sha(folder / "worker.log")
            except Exception as exc:
                cleanup.append(str(exc))
                record["cleanup_errors"] = cleanup
                record["normal_zero_active_verified"] = False
        if failure is None and not record["normal_zero_active_verified"]:
            failure = RuntimeError("supervisor closure not confirmed")
        if failure is None and not cleanup:
            record["status"] = "PROBE_COMPLETE" if mode == "probe" else "COMPLETE"
            report["status"] = "PREFLIGHT_READY_NO_MODEL_RUN" if mode == "probe" else "CASES_COMPLETE_PENDING_REVIEW"
        else:
            report["errors"].append({"type": type(failure).__name__,
                                     "message": str(failure), "cleanup": cleanup})
        record["elapsed_seconds"] = time.monotonic() - started
        host.dump(folder / "case_summary.json", record)
        host.dump(output / "r5_native_summary.json", report)
    if failure is not None:
        raise failure
    return host.sha(output / "r5_native_summary.json"), receipt_pin


def preflight_mineru(config: MinerUConfiguration, source: bytes, output: Path, *,
                     digital_layer_declared_reliable: bool, offline_confirmed: bool) -> str:
    """No SDK initialization or parse; the returned digest must be retained by the caller."""
    host.require(digital_layer_declared_reliable is True and offline_confirmed is True,
                 "explicit eligible digital profile and offline declaration required")
    host.require_host()
    pin, receipt = _run(config, _request(config, source), source, output, "probe")
    host.require(receipt is None, "unexpected preflight receipt")
    return pin


def _verify_preflight(folder: Path, pin: str, request: dict[str, Any]) -> None:
    aggregate = folder / "r5_native_summary.json"
    host.require(host.sha(aggregate) == pin, "preflight digest mismatch")
    report = host.load(aggregate)
    host.require(report["status"] == "PREFLIGHT_READY_NO_MODEL_RUN" and report["errors"] == []
                 and report["mode"] == "probe" and report["request"] == request
                 and report["package_pins"] == request["package_pins"],
                 "preflight not admitted for this request")
    case = folder / "document"
    record = host.load(case / "case_summary.json")
    host.require(report["cases"] == [record] and record["status"] == "PROBE_COMPLETE"
                 and record["returncode"] == 0 and record["normal_zero_active_verified"] is True
                 and record["active_processes_at_return"] == record["active_processes_before_close"] == 0
                 and not record.get("cleanup_errors")
                 and not any(record[k] for k in ("init_started", "parse_started", "parse_returned")),
                 "preflight closure not admitted")
    gate = host.load(case / "job_assigned.json")
    proof = host.load(case / "job_membership.json")
    host.verify_proof(proof, gate)
    host.require(gate["mode"] == "probe" and gate["helper_sha256"] == report["helper_sha256"]
                 and report["helper_sha256"] == request["package_pins"]["infra/adapters/mineru_execution.py"]
                 and proof == record["job_membership"]
                 and host.sha(case / "job_assigned.json") == record["job_gate_sha256"]
                 and host.sha(case / "job_membership.json") == record["job_membership_sha256"]
                 and host.sha(case / "worker.log") == record["log_sha256"]
                 and host.load(folder / "request.json") == request
                 and host.sha(folder / "source.pdf") == request["source_sha256"],
                 "preflight evidence mismatch")


def extract_mineru(config: MinerUConfiguration, invocation: MinerUInvocation,
                   source: bytes) -> ExtractionEvidence:
    """Capture once after independently pinned preflight and explicit authorization.

    No durable retry or recovery authority is created by this function.
    An uncertain/failed attempt must be preserved and reviewed by its caller.
    """
    host.require(invocation.digital_layer_declared_reliable is True and invocation.offline_confirmed is True
                 and invocation.personal_use_license_confirmed is True and invocation.execution_authorized is True,
                 "explicit digital eligibility, offline, license and execution authorization required")
    host.require_host()
    request = _request(config, source)
    host.require(not invocation.output.is_relative_to(invocation.preflight)
                 and not invocation.preflight.is_relative_to(invocation.output),
                 "capture output overlaps preflight evidence")
    _verify_preflight(invocation.preflight, invocation.expected_preflight_sha256, request)
    aggregate_pin, receipt_pin = _run(config, request, source, invocation.output, "capture",
                                      preflight_pin=invocation.expected_preflight_sha256)
    if receipt_pin is None:
        raise RuntimeError("capture receipt missing")
    return admit_capture(invocation.output / "document", source, receipt_pin,
                         invocation.output / "r5_native_summary.json", aggregate_pin)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder", type=Path, required=True)
    cli.add_argument("--job-name", required=True)
    cli.add_argument("--mode", choices=("probe", "capture"), required=True)
    args = cli.parse_args()
    _worker(args.folder, args.job_name, args.mode)
