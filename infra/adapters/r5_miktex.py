"""Common MiKTeX launcher. No native effect on import or evidence recovery."""
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

from infra.adapters import r5_miktex_worker as worker
from infra.adapters import r5_windows_job as win

NATIVE_CONTRACT = "r5.compilation.miktex.v1"
PIN = worker.PIN
MIB = worker.MIB
GIB = worker.GIB
ROOT = "investigacion_traductor_extractor"
AUTHORITY = "pprof_r5_pdf_compilation_authority_v1"
CLOSURE_FIELDS = ("assigned", "job_closed", "exact_job_member",
                  "normal_zero_active_verified", "active_processes_at_return",
                  "active_processes_before_close")
OUTCOME_FIELDS = ("returncode", "passes", "pdf_sha256", "pdf_bytes", "pages")
TOP = frozenset(("gate.json", "membership.json", "inputs.json", "launch.json",
                 "worker.py", "helper.py", "launcher.py", "worker.log", "job.json",
                 "resources.json", "version.log", "help.log", "preflight.json", "outcome.json"))
PASS = frozenset(("started.json", "return.json", "console.log", "confirmed.json",
                  "fls_inventory.json", *worker.OUTPUTS))


def authorize(pin: str, offline_confirmed: bool) -> None:
    """Before a new reservation, not before read-only recovery."""
    worker.host()
    win.require(offline_confirmed is True and pin == PIN, "Explicit offline declaration and pin required")
    win.require(win.sha(worker.compiler()) == pin, "Compiler identity differs")


def read_object(path: Path) -> dict:
    win.plain(path)
    win.require(path.is_file() and path.stat().st_size <= 64*MIB, "Invalid evidence JSON")
    obj = json.loads(path.read_bytes())
    win.require(isinstance(obj, dict), "Expected evidence object")
    return obj


def scan(root: Path, stats: dict[str, int], active: bool = False) -> int:
    root = win.plain(root)
    total = 0
    pending = [root]

    def vanished(path: Path) -> None:
        temp = root / "temp"
        if (active and ((path != temp and path.is_relative_to(temp))
                        or (path.parent == root and path.name in worker.OUTPUTS))):
            stats["transient_missing_observations"] = stats.get("transient_missing_observations", 0) + 1
        else:
            raise FileNotFoundError(str(path))

    while pending:
        directory = pending.pop()
        try:
            win.require(stat.S_ISDIR(win.plain(directory).lstat().st_mode), "Invalid workspace directory")
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        vanished(path)
                        continue
                    win.require(not stat.S_ISLNK(info.st_mode)
                                and not getattr(info, "st_file_attributes", 0) & 0x400,
                                "Workspace reparse")
                    if stat.S_ISDIR(info.st_mode):
                        pending.append(path)
                    else:
                        win.require(stat.S_ISREG(info.st_mode), "Unexpected workspace entry")
                        total += info.st_size
        except FileNotFoundError:
            vanished(directory)
    return total


def guard(work: Path, start: float, stats: dict[str, int], active: bool = False) -> None:
    ram, commit = win.memory()
    disk, size = shutil.disk_usage(work).free, scan(work, stats, active)
    for key, value in (("ram_min", ram), ("commit_min", commit), ("disk_min", disk)):
        stats[key] = min(stats.get(key, value), value)
    stats["workspace_max"] = max(stats.get("workspace_max", 0), size)
    win.require(ram >= 6*GIB+128*MIB and commit >= 512*MIB, "Memory reserve guard")
    win.require(disk >= 10*GIB+128*MIB and size <= 128*MIB, "Disk/workspace guard")
    win.require(time.monotonic()-start < 300, "Compilation deadline")


def evidence_inventory(evidence: Path, *, sync: bool = False) -> dict[str, dict[str, object]]:
    """Closed tree; read only during recovery. No traversal of reparse points."""
    win.plain(evidence)
    rows: dict[str, dict[str, object]] = {}
    total = 0
    for path in sorted(evidence.iterdir()):
        win.plain(path)
        if path.name == "manifest.json":
            win.require(path.is_file(), "Invalid manifest")
            continue
        if path.name in ("pass_1", "pass_2"):
            win.require(path.is_dir(), "Invalid pass directory")
            children = sorted(path.iterdir())
            win.require(bool(children), "Empty pass evidence")
            win.require(all(child.name in PASS for child in children), "Unexpected pass evidence")
        else:
            win.require(path.name in TOP, "Unexpected native evidence")
            children = [path]
        for child in children:
            win.plain(child)
            info = worker.record(child)
            total += child.stat().st_size
            win.require(total <= 128*MIB, "Native evidence exceeds limit")
            if sync:
                with child.open("r+b") as stream:
                    os.fsync(stream.fileno())
            rows[child.relative_to(evidence).as_posix()] = info
    return rows


def _workspace(work: Path, pin: str) -> Path:
    work = win.plain(work.absolute())
    base = Path.home().absolute() / ROOT / AUTHORITY
    parts = work.relative_to(base).parts
    win.require(len(parts) == 3 and re.fullmatch(r"[0-9a-f]{64}", parts[0]) is not None
                and parts[1] in ("1", "2") and parts[2] == "work", "Unexpected compilation workspace")
    attempt = read_object(work.parent / "attempt.json")
    win.require(attempt["compilation"] == parts[0] and attempt["attempt"] == int(parts[1])
                and attempt["inputs"]["contract"] == NATIVE_CONTRACT
                and attempt["inputs"]["compiler"] == pin, "Native reservation mismatch")
    win.require({p.name for p in work.iterdir()} == {"document.tex", "assets"}, "Workspace not fresh")
    return work


def supervise_miktex(work: Path, pin: str, *, offline_confirmed: bool = False) -> dict[str, object]:
    """Native effect, called only inside the canonical application reservation."""
    authorize(pin, offline_confirmed)
    work = _workspace(work, pin)
    start = time.monotonic()
    stats: dict[str, int] = {}
    guard(work, start, stats)
    evidence = work / "native_evidence"
    evidence.mkdir()
    temp = work / "temp"
    temp.mkdir()
    staged = worker.inputs(work)
    worker.durable(evidence / "inputs.json", staged)
    source = Path(worker.__file__).resolve()
    helper = Path(win.__file__).resolve()
    launcher = Path(__file__).resolve()
    pins = {}
    for label, path in (("worker", source), ("helper", helper), ("launcher", launcher)):
        data = win.plain(path).read_bytes()
        with (evidence / (label + ".py")).open("xb") as stream:
            stream.write(data)
        pins[label] = win.sha(evidence / (label + ".py"))
        win.require(win.sha(path) == pins[label], "Source identity drift")
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("TEX", "MIKTEX", "BIBINPUTS", "BSTINPUTS", "PYTHON"))}
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    job = win.Job()
    proc = None
    result: dict[str, object] = {"assigned": False, "job_closed": False}
    try:
        bootstrap = ("import sys,runpy;sys.path.insert(0,sys.argv.pop(1));"
                     "runpy.run_module('infra.adapters.r5_miktex_worker',run_name='__main__')")
        cmd = [sys.executable, "-I", "-B", "-u", "-c", bootstrap,
               str(source.parents[2]), str(work), job.name, pin, pins["worker"], pins["helper"], str(os.getpid())]
        worker.durable(evidence / "launch.json", {"command": cmd, "sources": pins,
                       "attempt_sha256": win.sha(work.parent / "attempt.json"),
                       "compiler": pin, "offline_confirmed": True})
        guard(work, start, stats)
        with (evidence / "worker.log").open("xb") as log:
            proc = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW"))
            job.assign(proc)
            result["assigned"] = True
            gate = {"job_name": job.name, "mode": "compile", "worker_sha256": pins["worker"],
                    "helper_sha256": pins["helper"], "compiler_sha256": pin,
                    "launcher_pid": os.getpid(), "worker_pid": proc.pid}
            worker.durable(evidence / "gate.tmp", gate)
            (evidence / "gate.tmp").rename(evidence / "gate.json")
            while proc.poll() is None:
                guard(work, start, stats, True)
                time.sleep(.5)
            result["worker_returncode"] = proc.returncode
            result["active_processes_at_return"] = job.active()
            win.require(proc.returncode == 0 and result["active_processes_at_return"] == 0,
                        "Worker or Job closure failed")
            win.verify_proof(read_object(evidence / "membership.json"), gate)
            result.update(exact_job_member=True, normal_zero_active_verified=True,
                          peak_commit_bytes=job.peak(), active_processes_before_close=job.active())
            win.require(result["active_processes_before_close"] == 0, "Unexpected active Job")
    finally:
        try:
            job.close()
            result["job_closed"] = True
        finally:
            if proc is not None and proc.poll() is None:
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=20)
            worker.durable(evidence / "job.json", result)
    guard(work, start, stats)
    for label, path in (("worker", source), ("helper", helper), ("launcher", launcher)):
        win.require(win.sha(path) == pins[label], "Source identity drift")
    win.require(win.sha(worker.compiler()) == pin and worker.inputs(work) == staged,
                "Compiler or input drift")
    worker.durable(evidence / "resources.json", stats)
    outcome = read_object(evidence / "outcome.json")
    closure = {k: result[k] for k in CLOSURE_FIELDS}
    closure.update({k: outcome[k] for k in OUTCOME_FIELDS})
    closure["compiler_sha256"] = pin
    worker.durable(evidence / "manifest.json", evidence_inventory(evidence, sync=True))
    closure["evidence_sha256"] = win.sha(evidence / "manifest.json")
    guard(work, start, stats)
    return closure
