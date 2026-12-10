"""Win32 primitives adapted from PR114 historical_job.py (SHA256 4918b587...703ac).

No native API call at import. The caller must gate the worker after assignment.
"""
import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path
import re
import stat
import uuid


def require(ok: object, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def plain(path: Path) -> Path:
    for item in (path, *path.parents):
        info = item.lstat()
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & 0x400,
                "Reparse path: " + str(item))
    return path


def sha(path: Path) -> str:
    with plain(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _dll(name: str):
    require(os.name == "nt", "Windows Job requires Windows")
    return getattr(ctypes, "WinDLL")(name, use_last_error=True)


def _error():
    return getattr(ctypes, "WinError")(getattr(ctypes, "get_last_error")())


def memory() -> tuple[int, int]:
    class PI(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD)] + [
            (n, ctypes.c_size_t) for n in ("CommitTotal", "CommitLimit", "CommitPeak",
                "PhysicalTotal", "PhysicalAvailable", "SystemCache", "KernelTotal",
                "KernelPaged", "KernelNonpaged", "PageSize")] + [
            (n, wintypes.DWORD) for n in ("HandleCount", "ProcessCount", "ThreadCount")]
    p = PI()
    p.cb = ctypes.sizeof(p)
    f = _dll("psapi").GetPerformanceInfo
    f.argtypes = [ctypes.POINTER(PI), wintypes.DWORD]
    f.restype = wintypes.BOOL
    if not f(ctypes.byref(p), p.cb):
        raise _error()
    return p.PhysicalAvailable * p.PageSize, (p.CommitLimit - p.CommitTotal) * p.PageSize


class Job:
    def __init__(self):
        self.name = "Local\\R5-Compile-" + uuid.uuid4().hex

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                        ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD),
                        ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t),
                        ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t),
                        ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(x, ctypes.c_ulonglong) for x in ("ReadOperationCount",
                "WriteOperationCount", "OtherOperationCount", "ReadTransferCount",
                "WriteTransferCount", "OtherTransferCount")]

        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO)] + [
                (x, ctypes.c_size_t) for x in ("ProcessMemoryLimit", "JobMemoryLimit",
                 "PeakProcessMemoryUsed", "PeakJobMemoryUsed")]

        self.k = _dll("kernel32")
        self.ext = Extended
        for name, args, ret in [
            ("CreateJobObjectW", [ctypes.c_void_p, wintypes.LPCWSTR], wintypes.HANDLE),
            ("SetInformationJobObject", [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                        wintypes.DWORD], wintypes.BOOL),
            ("AssignProcessToJobObject", [wintypes.HANDLE, wintypes.HANDLE], wintypes.BOOL),
            ("QueryInformationJobObject", [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                          wintypes.DWORD, ctypes.c_void_p], wintypes.BOOL),
            ("CloseHandle", [wintypes.HANDLE], wintypes.BOOL),
        ]:
            f = getattr(self.k, name)
            f.argtypes = args
            f.restype = ret
        getattr(ctypes, "set_last_error")(0)
        self.h = self.k.CreateJobObjectW(None, self.name)
        err = getattr(ctypes, "get_last_error")()
        if not self.h:
            raise getattr(ctypes, "WinError")(err)
        if err == 183:
            self.close()
            raise RuntimeError("Job name collision")
        e = Extended()
        e.BasicLimitInformation.LimitFlags = 0x2000
        if not self.k.SetInformationJobObject(self.h, 9, ctypes.byref(e), ctypes.sizeof(e)):
            error = _error()
            self.close()
            raise error

    def assign(self, process) -> None:
        if not self.k.AssignProcessToJobObject(self.h, wintypes.HANDLE(int(process._handle))):
            raise _error()

    def active(self) -> int:
        class Accounting(ctypes.Structure):
            _fields_ = [(n, ctypes.c_longlong) for n in ("TotalUserTime", "TotalKernelTime",
                "ThisPeriodTotalUserTime", "ThisPeriodTotalKernelTime")] + [
                (n, wintypes.DWORD) for n in ("TotalPageFaultCount", "TotalProcesses",
                                             "ActiveProcesses", "TotalTerminatedProcesses")]
        value = Accounting()
        if not self.k.QueryInformationJobObject(self.h, 1, ctypes.byref(value), ctypes.sizeof(value), None):
            raise _error()
        return int(value.ActiveProcesses)

    def peak(self) -> int | None:
        e = self.ext()
        if self.k.QueryInformationJobObject(self.h, 9, ctypes.byref(e), ctypes.sizeof(e), None):
            return int(e.PeakJobMemoryUsed)
        return None

    def close(self) -> None:
        if self.h:
            if not self.k.CloseHandle(self.h):
                raise _error()
            self.h = None


def valid_name(name: str) -> bool:
    return isinstance(name, str) and re.fullmatch(r"Local\\R5-Compile-[0-9a-f]{32}", name) is not None


def in_exact_job(name: str) -> bool:
    require(valid_name(name), "invalid Job name")
    k = _dll("kernel32")
    for n, args, ret in [
        ("OpenJobObjectW", [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR], wintypes.HANDLE),
        ("GetCurrentProcess", [], wintypes.HANDLE),
        ("IsProcessInJob", [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)], wintypes.BOOL),
        ("CloseHandle", [wintypes.HANDLE], wintypes.BOOL),
    ]:
        f = getattr(k, n)
        f.argtypes = args
        f.restype = ret
    h = k.OpenJobObjectW(0x0004, False, name)
    if not h:
        raise _error()
    try:
        member = wintypes.BOOL()
        if not k.IsProcessInJob(k.GetCurrentProcess(), h, ctypes.byref(member)):
            raise _error()
        return bool(member.value)
    finally:
        if not k.CloseHandle(h):
            raise _error()


def verify_gate(gate: dict, name: str, worker_sha256: str, helper_sha256: str,
                compiler_sha256: str, parent_pid: int, worker_pid: int) -> None:
    require(valid_name(name) and gate == {"job_name": name, "mode": "compile",
            "worker_sha256": worker_sha256, "helper_sha256": helper_sha256,
            "compiler_sha256": compiler_sha256, "launcher_pid": parent_pid,
            "worker_pid": worker_pid} and all(type(gate[k]) is int and gate[k] > 0
            for k in ("launcher_pid", "worker_pid")), "Job gate identity mismatch")


def verify_proof(proof: dict, gate: dict) -> None:
    require(proof == dict(gate, exact_job_member=True)
            and proof.get("exact_job_member") is True
            and all(type(proof[k]) is int for k in ("launcher_pid", "worker_pid")),
            "Missing or invalid exact Job proof")
