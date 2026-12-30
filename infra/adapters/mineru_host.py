"""Windows host primitives recovered from the PR106 V2 supervisor.

No SDK import, provisioning, network change or execution on import.
The limits are sampled guards, not operating-system quotas.
"""
import ctypes
from ctypes import wintypes
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
from typing import Any
from collections.abc import Callable
import uuid

GIB = 1024 ** 3
MIB = 1024 ** 2
# PR106 inventory with exactly these four Windows wheel replacements.
PROVIDER_VERSIONS = {"mineru": "4.4.6", "docvortex": "0.8.13",
                     "mineru-llama-cpp": "0.2.1", "mineru-vl-utils": "2.0.9"}
VERSIONS_SHA256 = "7e650efa067c0c8a2761695a08f3e8dffc3e8be6db8f73fe92ca3395c9e1f6c4"
PDF_OPTIONS = {"pdf_render_dpi": 300, "pdf_auto_upscale": True, "long_page_pagination": "off"}
MODEL_PINS = (
    ("Layout/PP-DocLayoutV2/inference.onnx", 213963712, "cd540dc296ff3115fe78efa65b68501e6a8dc74b198acc9834a725ffaa095aac"),
    ("Layout/PP-DocLayoutV2/inference.yml", 1482, "93100e0fb2cd76b9d246a853deea85e191d8333b2cfca7be76e82e4c4ebfa819"),
    ("MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M.onnx", 591263297, "20a32595c2b30282dcd069e6295e9fad96115697beb66acb9b681b814006d193"),
    ("MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M_inference.yml", 2244564, "87b5f3d7f2b2fe553627d77b37f496608ca150ebd0ef62d362591edca47b5538"),
    ("OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx", 21159378, "5435fd747c9e0efe15a96d0b378d5bd157e9492ed8fd80edf08f30d02fa24634"),
    ("OCR/paddleocr/ch_PP-OCRv6_small_rec_inference.yml", 150752, "c0541b06832948d7d3052e9ac6b572c6063d79ecd800493f4ec14d1b901c16d7"),
    ("OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx", 1780590, "193bab7a04fca699a6c82e6abb5b81bdb28177f0abd4062552b04908dafb19f8"),
    ("OCR/paddleocr/ch_PP-OCRv6_tiny_det_inference.yml", 1068, "a1fa68ab31e29252936328e728633180908f997023d9eacb81f175e326676554"),
    ("OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx", 4769171, "3e190df84542c2756975febe8f73603b587a23c7f7badfdd3fc8a986540d5bc0"),
    ("OCR/paddleocr/seal_PP-OCRv4_det_inference.yml", 711, "e5b8dd5a727602bdd526d9db152cc767bc761198c453460df7c8f7ae59d2ea3c"),
    ("Table/PP-LCNet_x1_0_table_cls.onnx", 6776877, "c84bf1d79c1c74d534b5b12adb14dd12151c42f7ae3e4be4f1042b830f80b949"),
    ("Table/slanet-plus.onnx", 7758650, "f74953de6868a1da7117407ef3a51ff877a97bad72e9368a857c8c274e1f5d69"),
    ("Table/unet.onnx", 8335007, "0ea48d3a17e35ef5c2e498a5e799566073234d39b1079ca21d9f4fafe73c6d20"),
)
PS = r"""$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$a=@(Get-NetAdapter -IncludeHidden | Select-Object ifIndex,Status,HardwareInterface)
$r=@(Get-NetRoute -ErrorAction Stop | Where-Object {$_.DestinationPrefix -in @('0.0.0.0/0','::/0')} | Select-Object InterfaceIndex,DestinationPrefix)
[PSCustomObject]@{adapters=$a;routes=$r} | ConvertTo-Json -Depth 5 -Compress
"""


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def require_host() -> None:
    require(os.name == "nt" and sys.version_info[:3] == (3, 11, 9)
            and sys.maxsize > 2**32, "Windows x64 Python 3.11.9 required")


def plain(path: Path) -> Path:
    require(path.is_absolute() and ".." not in path.parts, "absolute non-traversing path required")
    for item in (path, *path.parents):
        info = item.lstat()
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & 0x400,
                "reparse path: " + str(item))
    return path


def sha(path: Path) -> str:
    with plain(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path: Path, obj: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2, allow_nan=False)


def load(path: Path) -> Any:
    return json.loads(plain(path).read_bytes())


def version_digest(versions: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(versions, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def check_versions(venv: Path) -> dict[str, str]:
    cfg = plain(venv / "pyvenv.cfg").read_text(encoding="utf-8")
    require(any(line.strip().lower() == "include-system-site-packages = false"
                for line in cfg.splitlines()), "venv isolation not established")
    site = plain(venv / "Lib" / "site-packages")
    found: dict[str, str] = {}
    for distribution in metadata.distributions(path=[str(site)]):
        name = re.sub(r"[-_.]+", "-", distribution.metadata["Name"]).lower()
        require(name not in found, "duplicate distribution: " + name)
        found[name] = distribution.version
    require(len(found) == 119 and version_digest(found) == VERSIONS_SHA256,
            "MinerU 4.4.6 distribution inventory differs")
    return found


def verify_models(root: Path, check: Callable[[], None]) -> list[dict[str, Any]]:
    verified = []
    for relative, size, digest in MODEL_PINS:
        path = plain(root / "MinerU-4_models_onnx" / relative)
        require(path.is_file() and path.stat().st_size == size, "model size mismatch: " + relative)
        h = hashlib.sha256()
        count = 0
        with path.open("rb") as stream:
            while block := stream.read(8 * MIB):
                h.update(block)
                count += len(block)
                check()
        require(count == size and h.hexdigest() == digest, "model digest mismatch: " + relative)
        verified.append({"path": relative, "bytes": size, "sha256": digest})
    return verified


def _dll(name: str) -> Any:
    return getattr(ctypes, "WinDLL")(name, use_last_error=True)


def _error() -> OSError:
    return getattr(ctypes, "WinError")(getattr(ctypes, "get_last_error")())


def memory() -> tuple[int, int]:
    class PI(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in (
            "CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal", "PhysicalAvailable",
            "SystemCache", "KernelTotal", "KernelPaged", "KernelNonpaged", "PageSize"
        )] + [(n, wintypes.DWORD) for n in ("HandleCount", "ProcessCount", "ThreadCount")]
    info: Any = PI()
    info.cb = ctypes.sizeof(info)
    f = _dll("psapi").GetPerformanceInfo
    f.argtypes = [ctypes.POINTER(PI), wintypes.DWORD]
    f.restype = wintypes.BOOL
    if not f(ctypes.byref(info), info.cb):
        raise _error()
    return info.PhysicalAvailable * info.PageSize, (info.CommitLimit - info.CommitTotal) * info.PageSize


def assess_network(data: Any) -> dict[str, list[Any]]:
    adapters, routes = data["adapters"], data["routes"]
    require(isinstance(adapters, list) and isinstance(routes, list) and bool(adapters),
            "unexpected network inventory")
    require(all(type(x["HardwareInterface"]) is bool and isinstance(x["Status"], str)
                for x in adapters), "unexpected adapter fields")
    inactive = {"disconnected", "disabled", "not present", "notpresent", "lowerlayerdown"}
    physical = [x["ifIndex"] for x in adapters if x["HardwareInterface"]
                and x["Status"].lower() not in inactive]
    active, residual = [], []
    for route in routes:
        states = [x["Status"].lower() for x in adapters if x["ifIndex"] == route["InterfaceIndex"]]
        (residual if states and all(s in inactive for s in states) else active).append(route)
    return {"physical_active_or_unknown": physical, "active_or_unknown_default_routes": active,
            "residual_default_routes": residual}


def offline(report: dict[str, Any]) -> None:
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", PS],
                            capture_output=True, timeout=20, check=True)
    state = assess_network(json.loads(result.stdout.decode("utf-8-sig")))
    report.setdefault("network_checks", []).append(state)
    require(not state["physical_active_or_unknown"] and not state["active_or_unknown_default_routes"],
            "external network active or unknown")


def wait_worker(proc: subprocess.Popen[bytes], guard: Callable[[], None],
                network_report: dict[str, Any] | None = None) -> None:
    """Wait for an already assigned worker; the caller owns validation and cleanup."""
    last_net = time.monotonic()
    while proc.poll() is None:
        guard()
        if network_report is not None and time.monotonic() - last_net >= 15:
            offline(network_report)
            last_net = time.monotonic()
        time.sleep(.5)


def sample(root: Path, record: dict[str, Any], start: float, limit: float) -> None:
    ram, commit = memory()
    disk = shutil.disk_usage(root).free
    size = 0
    for path in root.rglob("*"):
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
                "unexpected reparse in workspace")
        if stat.S_ISREG(info.st_mode):
            size += info.st_size
    for key, value in (("min_ram_available_bytes", ram), ("min_commit_headroom_bytes", commit),
                       ("min_disk_free_bytes", disk)):
        record[key] = min(record.get(key, value), value)
    record["max_workspace_bytes"] = max(record.get("max_workspace_bytes", 0), size)
    require(ram >= 6 * GIB + 128 * MIB, "RAM reserve guard")
    require(commit >= 512 * MIB, "commit guard")
    require(disk >= 10 * GIB + 128 * MIB, "disk reserve guard")
    require(size <= GIB - 128 * MIB, "workspace preventive guard")
    require(time.monotonic() - start < limit, "preventive deadline")


class Job:
    """Private named Windows Job, with kill-on-close and exact membership gate."""
    def __init__(self) -> None:
        self.name = "Local\\R5-extraction-" + uuid.uuid4().hex

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                        ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", wintypes.DWORD),
                        ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t),
                        ("ActiveProcessLimit", wintypes.DWORD), ("Affinity", ctypes.c_size_t),
                        ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in ("ReadOperationCount", "WriteOperationCount",
                        "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO)] + [
                (n, ctypes.c_size_t) for n in ("ProcessMemoryLimit", "JobMemoryLimit",
                                              "PeakProcessMemoryUsed", "PeakJobMemoryUsed")]

        self.k = _dll("kernel32")
        self.ext = Extended
        for name, args, ret in (
            ("CreateJobObjectW", [ctypes.c_void_p, wintypes.LPCWSTR], wintypes.HANDLE),
            ("SetInformationJobObject", [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD], wintypes.BOOL),
            ("AssignProcessToJobObject", [wintypes.HANDLE, wintypes.HANDLE], wintypes.BOOL),
            ("QueryInformationJobObject", [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                           wintypes.DWORD, ctypes.c_void_p], wintypes.BOOL),
            ("CloseHandle", [wintypes.HANDLE], wintypes.BOOL),
        ):
            f = getattr(self.k, name)
            f.argtypes, f.restype = args, ret
        getattr(ctypes, "set_last_error")(0)
        self.h = self.k.CreateJobObjectW(None, self.name)
        err = getattr(ctypes, "get_last_error")()
        if not self.h:
            raise _error()
        if err == 183:
            self.close()
            raise RuntimeError("Job name collision")
        extended: Any = Extended()
        extended.BasicLimitInformation.LimitFlags = 0x2000
        if not self.k.SetInformationJobObject(self.h, 9, ctypes.byref(extended), ctypes.sizeof(extended)):
            error = _error()
            self.close()
            raise error

    def assign(self, proc: subprocess.Popen[bytes]) -> None:
        if not self.k.AssignProcessToJobObject(self.h, wintypes.HANDLE(int(getattr(proc, "_handle")))):
            raise _error()

    def active(self) -> int:
        class Accounting(ctypes.Structure):
            _fields_ = [(n, ctypes.c_longlong) for n in ("TotalUserTime", "TotalKernelTime",
                        "ThisPeriodTotalUserTime", "ThisPeriodTotalKernelTime")] + [
                        (n, wintypes.DWORD) for n in ("TotalPageFaultCount", "TotalProcesses",
                                                     "ActiveProcesses", "TotalTerminatedProcesses")]
        value: Any = Accounting()
        if not self.k.QueryInformationJobObject(self.h, 1, ctypes.byref(value), ctypes.sizeof(value), None):
            raise _error()
        return int(value.ActiveProcesses)

    def peak(self) -> int | None:
        value: Any = self.ext()
        if self.k.QueryInformationJobObject(self.h, 9, ctypes.byref(value), ctypes.sizeof(value), None):
            return int(value.PeakJobMemoryUsed)
        return None

    def close(self) -> None:
        if self.h:
            if not self.k.CloseHandle(self.h):
                raise _error()
            self.h = None


def close_worker(job: Job | None, proc: subprocess.Popen[bytes] | None,
                 report: dict[str, Any]) -> None:
    """Collect T2/compiler closure observations; never decide success here."""
    if job is not None:
        try:
            report["active_processes_before_close"] = job.active()
            report["peak_job_commit_bytes"] = job.peak()
        except Exception as exc:
            report["errors"].append(str(exc))
        try:
            job.close()
            report["job_closed"] = True
        except Exception as exc:
            report["errors"].append(str(exc))
    if proc is not None:
        try:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)
        except Exception as exc:
            report["errors"].append(str(exc))


def in_exact_job(name: str) -> bool:
    k = _dll("kernel32")
    for n, args, ret in (
        ("OpenJobObjectW", [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR], wintypes.HANDLE),
        ("GetCurrentProcess", [], wintypes.HANDLE),
        ("IsProcessInJob", [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)], wintypes.BOOL),
        ("CloseHandle", [wintypes.HANDLE], wintypes.BOOL),
    ):
        f = getattr(k, n)
        f.argtypes, f.restype = args, ret
    handle = k.OpenJobObjectW(0x0004, False, name)
    if not handle:
        raise _error()
    try:
        member = wintypes.BOOL()
        if not k.IsProcessInJob(k.GetCurrentProcess(), handle, ctypes.byref(member)):
            raise _error()
        return bool(member.value)
    finally:
        if not k.CloseHandle(handle):
            raise _error()


def gate_proof(gate: Any, name: str, helper: str, mode: str, member_check: Callable[[str], bool]) -> dict[str, Any]:
    require(re.fullmatch(r"Local\\R5-extraction-[0-9a-f]{32}", name) is not None
            and isinstance(gate, dict) and set(gate) == {"job_name", "launcher_pid", "helper_sha256", "mode"}
            and gate["job_name"] == name and gate["helper_sha256"] == helper and gate["mode"] == mode
            and type(gate["launcher_pid"]) is int and gate["launcher_pid"] > 0, "Job gate identity mismatch")
    require(member_check(name) is True, "worker not in assigned Job")
    return dict(gate, worker_pid=os.getpid(), parent_pid=os.getppid(), exact_job_member=True)


def verify_proof(proof: Any, gate: dict[str, Any]) -> None:
    require(set(gate) == {"job_name", "launcher_pid", "helper_sha256", "mode"}
            and isinstance(gate["job_name"], str)
            and re.fullmatch(r"Local\\R5-extraction-[0-9a-f]{32}", gate["job_name"]) is not None
            and type(gate["launcher_pid"]) is int and gate["launcher_pid"] > 0
            and isinstance(gate["helper_sha256"], str)
            and re.fullmatch(r"[0-9a-f]{64}", gate["helper_sha256"]) is not None
            and gate["mode"] in ("probe", "capture"), "invalid supervisor gate")
    require(isinstance(proof, dict) and set(proof) == set(gate) | {"worker_pid", "parent_pid", "exact_job_member"}
            and all(proof[k] == v for k, v in gate.items()) and proof["exact_job_member"] is True
            and type(proof["worker_pid"]) is int and proof["worker_pid"] > 0
            and type(proof["parent_pid"]) is int and proof["parent_pid"] >= 0,
            "missing or invalid exact Job proof")


def worker_env(folder: Path) -> dict[str, str]:
    cache, tmp = folder / "local_cache", folder / "local_temp"
    cache.mkdir()
    tmp.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith((
        "HF_", "HUGGINGFACE_", "TRANSFORMERS_", "MINERU_", "DOCVORTEX_", "PYTHON", "TORCH_", "PADDLE_",
        "PADDLEOCR_", "OMP_", "MKL_", "OPENBLAS_")) and k.upper() not in (
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "CUDA_VISIBLE_DEVICES")}
    env.update(HF_HUB_OFFLINE="1", HUGGINGFACE_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
               HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", CUDA_VISIBLE_DEVICES="",
               OMP_NUM_THREADS="6", MKL_NUM_THREADS="6", OPENBLAS_NUM_THREADS="6",
               HF_HOME=str(cache / "hf"), HF_HUB_CACHE=str(cache / "hf/hub"),
               TORCH_HOME=str(cache / "torch"), XDG_CACHE_HOME=str(cache), TEMP=str(tmp), TMP=str(tmp))
    return env
