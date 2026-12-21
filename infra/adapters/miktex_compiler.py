"""Private MiKTeX development materialization and closed-result recovery/transfer.

One temporary worker in the existing Windows Job. A trusted application caller
has independently admitted the composition and authorized this invocation.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).absolute().parents[2]))

from core.chunking.protected_unit import identity
from core.extraction.document_evidence import image_suffix
from infra.adapters import mineru_host as host

COMPILER = (2736640, "37659e30ba4537584b6418de22ce310247128edbc1481fc97fd9b24260f11caf")
FINDER = (131072, "7df1c26b6d5e5486a93bf547c52d7aaed4b12bfdc05e6e7b72fb52171cd468e4")
FLAGS = ("-disable-installer", "-disable-write18", "-dont-parse-first-line",
         "-halt-on-error", "-interaction=nonstopmode", "-recorder",
         "-record-package-usages=packages.txt")
RESOURCES = ("article.cls", "fontenc.sty", "inputenc.sty", "geometry.sty", "amsmath.sty",
             "amssymb.sty", "graphicx.sty", "hyperref.sty", "t1cmr.fd", "cmr10.tfm",
             "cmmi10.tfm", "cmsy10.tfm", "msbm10.tfm", "cm-super-t1.map",
             "cm-super-ts1.map", "cm-super-t1.enc", "cm-super-ts1.enc", "sfrm1095.pfb",
             "sfrm0900.pfb", "sfrm0700.pfb", "sfrm1000.pfb", "sfbx1200.pfb",
             "sfti0900.pfb", "sftt0900.pfb", "glyphtounicode.tex", "babel.sty",
             "spanish.ldf", "hyph-es.tex", "size10.clo", "sfrm0800.pfb",
             "sfti0800.pfb", "sftt0800.pfb")
FONT_CANDIDATES = ("ecrm1095.tfm", "ecrm1095.mf", "ecrm1000.tfm",
                   "ecrm1000.mf", "sfrm1095.pfb")
FILE_LIMIT = 64 * host.MIB
WORKSPACE_LIMIT = 128 * host.MIB
OUTPUTS = ("document.log", "document.fls", "document.pdf", "packages.txt")
AUXILIARY = ("document.aux", "document.out")


@dataclass(frozen=True, slots=True)
class CompiledArtifact:
    pdf: Path
    sha256: str
    size: int
    pages_reported: int
    passes: int
    rerun_requested_after_final: bool
    layout_warnings: tuple[str, ...] = ()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _write(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _regular(path: Path) -> Path:
    host.plain(path)
    host.require(stat.S_ISREG(path.lstat().st_mode), "not a regular file: " + str(path))
    return path


def _record(path: Path) -> dict[str, Any]:
    path = _regular(path)
    size = path.stat().st_size
    host.require(size <= FILE_LIMIT, "compilation file limit")
    return {"bytes": size, "sha256": host.sha(path)}


def _read(path: Path) -> bytes:
    path = _regular(path)
    host.require(path.stat().st_size <= FILE_LIMIT, "compilation file limit")
    with path.open("rb") as stream:
        raw = stream.read(FILE_LIMIT + 1)
    host.require(len(raw) <= FILE_LIMIT, "compilation file limit")
    return raw


def _load(path: Path) -> Any:
    return json.loads(_read(path))


def _pin(data: bytes) -> dict[str, Any]:
    return {"bytes": len(data), "sha256": _sha(data)}


def _input_files(confirmed: str, composition: str, tex: bytes,
                 assets: tuple[tuple[str, bytes], ...]) -> tuple[tuple[str, bytes], ...]:
    host.require(re.fullmatch(r"[0-9a-f]{64}", confirmed) is not None,
                 "invalid confirmed input identity")
    host.require(type(tex) is bytes and bool(tex), "empty or invalid TeX")
    names = tuple(name for name, _ in assets)
    host.require(names == tuple(sorted(set(names))), "asset order or uniqueness differs")
    for name, data in assets:
        host.require(type(data) is bytes and bool(image_suffix(data))
                     and name == "assets/" + _sha(data) + image_suffix(data),
                     "asset identity differs")
    host.require(composition == identity({"contract": "r5.recovered-composition.v1",
                 "confirmed_input": confirmed, "tex": _sha(tex),
                 "assets": [(name, _sha(data)) for name, data in assets]}),
                 "composition identity differs")
    files = (("document.tex", tex), *assets)
    host.require(all(len(data) <= FILE_LIMIT for _, data in files)
                 and sum(len(data) for _, data in files) < WORKSPACE_LIMIT,
                 "composition exceeds development limits")
    return files


def _class_resources(tex: bytes) -> tuple[str, ...]:
    # Only fixed resource names from the composer's class declaration reach findtexmf.
    if re.search(rb"^\\documentclass\[[^\r\n\]]+\]\{book\}\r?$", tex, re.MULTILINE):
        return tuple("book.cls" if name == "article.cls" else name for name in RESOURCES)
    return RESOURCES


def _verify_inputs(work: Path, request: dict[str, Any]) -> tuple[str, ...]:
    files = request["files"]
    host.require(isinstance(files, dict) and "document.tex" in files
                 and all(name == "document.tex" or
                         re.fullmatch(r"assets/[0-9a-f]{64}\.(?:jpg|png)", name) is not None
                         for name in files), "invalid staged input names")
    assets = tuple((name, _read(work / name)) for name in sorted(files)
                   if name != "document.tex")
    tex = _read(work / "document.tex")
    actual = _input_files(request["confirmed"], request["composition"], tex, assets)
    host.require(files == {name: _pin(data) for name, data in actual},
                 "staged input differs")
    host.require({p.name for p in (work / "assets").iterdir()} ==
                 {Path(name).name for name, _ in assets}, "staged asset set differs")
    return _class_resources(tex)


def _binary(path: Path, expected: tuple[int, str]) -> None:
    host.require(_record(path) == {"bytes": expected[0], "sha256": expected[1]},
                 "MiKTeX binary identity differs: " + path.name)


def _binaries(compiler: Path) -> None:
    host.require(compiler.name.casefold() == "pdflatex.exe", "explicit pdfLaTeX required")
    _binary(compiler, COMPILER)
    _binary(compiler.with_name("findtexmf.exe"), FINDER)


def _code() -> dict[str, str]:
    worker = Path(__file__).absolute()
    return {p.name: host.sha(_regular(p)) for p in
            (worker, worker.with_name("mineru_host.py"))}


def _environment(root: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("TEX", "MIKTEX", "BIBINPUTS", "BSTINPUTS", "PYTHON"))
           and k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY")}
    env.update({k: str(root / "temp") for k in ("TEMP", "TMP", "TMPDIR")})
    return env


def _workspace_bytes(root: Path, active: bool) -> int:
    total = 0
    pending = [host.plain(root)]
    while pending:
        path = pending.pop()
        try:
            info = path.lstat()
            host.require(not stat.S_ISLNK(info.st_mode)
                         and not getattr(info, "st_file_attributes", 0) & 0x400,
                         "reparse in compilation workspace")
            if stat.S_ISDIR(info.st_mode):
                with os.scandir(path) as entries:
                    pending.extend(Path(entry.path) for entry in entries)
            elif stat.S_ISREG(info.st_mode):
                host.require(info.st_size <= FILE_LIMIT, "compilation file limit")
                total += info.st_size
            else:
                raise RuntimeError("unexpected compilation workspace entry")
        except FileNotFoundError:
            transient = (path != root / "temp" and path.is_relative_to(root / "temp")
                         or path.parent == root / "work" and path.name in OUTPUTS + AUXILIARY)
            if not (active and transient):
                raise
    return total


def _guard(root: Path, start: float, report: dict[str, Any], *, active: bool) -> None:
    ram, commit = host.memory()
    disk = shutil.disk_usage(root).free
    size = _workspace_bytes(root, active)
    for key, value in (("min_ram", ram), ("min_commit", commit), ("min_disk", disk)):
        report[key] = min(report.get(key, value), value)
    report["max_workspace"] = max(report.get("max_workspace", 0), size)
    host.require(ram >= 6 * host.GIB + 128 * host.MIB and commit >= 512 * host.MIB,
                 "compilation memory guard")
    host.require(disk >= 10 * host.GIB + 128 * host.MIB, "compilation disk guard")
    host.require(size <= WORKSPACE_LIMIT, "compilation workspace guard")
    host.require(time.monotonic() - start < 300, "compilation deadline")


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("mbcs")


def _query(root: Path, label: str, command: list[str]) -> tuple[int, bytes]:
    folder = root / "queries"
    with (folder / (label + ".out")).open("xb") as output, \
            (folder / (label + ".err")).open("xb") as error:
        result = subprocess.run(command, cwd=root / "work", stdin=subprocess.DEVNULL,
                                stdout=output, stderr=error, timeout=10, check=False)
    return result.returncode, _read(folder / (label + ".out"))


def _validate_help(raw: bytes) -> None:
    options = set(re.findall(rb"^\s+-{1,2}([a-z][a-z0-9-]*)(?=[= \t\r\n]|$)", raw, re.M))
    host.require(all(flag.split("=")[0].lstrip("-").encode() in options for flag in FLAGS),
                 "required compiler flags absent")


def _preflight(root: Path, compiler: Path, required: tuple[str, ...] = RESOURCES) -> None:
    _binaries(compiler)
    (root / "queries").mkdir()
    rc, version = _query(root, "version", [str(compiler), "--version"])
    host.require(rc == 0 and b"MiKTeX-pdfTeX 4.21 (MiKTeX 25.4)" in version,
                 "unexpected MiKTeX version")
    rc, helptext = _query(root, "help", [str(compiler), "--help"])
    host.require(rc == 0, "compiler help failed")
    _validate_help(helptext)
    finder = compiler.with_name("findtexmf.exe")
    resources: dict[str, Any] = {}
    candidates: dict[str, Any] = {}
    # One exclusive query log per resource; overlapping roles share its evidence.
    for name in dict.fromkeys(required + FONT_CANDIDATES):
        rc, raw = _query(root, name, [str(finder), name])
        if name not in required and (rc != 0 or not raw.strip()):
            continue
        host.require(rc == 0 and bool(raw.strip()), "missing TeX resource " + name)
        path = _regular(Path(_decode(raw).strip()))
        host.require(path.name.casefold() == name.casefold(), "resource path differs")
        entry = {"path": str(path), **_record(path)}
        if name in required:
            resources[name] = entry
        if name in FONT_CANDIDATES:
            candidates[name] = entry
    host.require(any(name.startswith("ecrm1095.") for name in candidates)
                 or "sfrm1095.pfb" in candidates, "T1 main font unavailable")
    _write(root / "preflight.json", _json({"compiler": _record(compiler),
           "finder": _record(finder), "resources": resources, "font_candidates": candidates,
           "flags": FLAGS}))


def _verify_resources(root: Path, required: tuple[str, ...] = RESOURCES) -> None:
    data = _load(root / "preflight.json")
    host.require(data["compiler"] == {"bytes": COMPILER[0], "sha256": COMPILER[1]}
                 and data["finder"] == {"bytes": FINDER[0], "sha256": FINDER[1]}
                 and set(data["resources"]) == set(required)
                 and tuple(data["flags"]) == FLAGS, "preflight inventory differs")
    host.require(set(data["font_candidates"]) <= set(FONT_CANDIDATES)
                 and (any(name.startswith("ecrm1095.") for name in data["font_candidates"])
                      or "sfrm1095.pfb" in data["font_candidates"]), "font inventory differs")
    host.require(all(data["resources"][name] == data["font_candidates"].get(name)
                     for name in set(required) & set(FONT_CANDIDATES)),
                 "overlapping font evidence differs")
    for name, entry in (data["resources"] | data["font_candidates"]).items():
        path = Path(entry["path"])
        host.require(path.name.casefold() == name.casefold()
                     and _record(path) == {"bytes": entry["bytes"], "sha256": entry["sha256"]},
                     "preflight resource changed: " + name)


def _pdf_record(folder: Path) -> dict[str, Any]:
    pdf = _read(folder / "document.pdf")
    matches = re.findall(rb"Output written on\s+document\.pdf\s+\((\d+) pages?,\s*(\d+) bytes\)",
                         _read(folder / "document.log"))
    host.require(len(matches) == 1, "PDF output log missing or ambiguous")
    pages, size = map(int, matches[0])
    host.require(0 < pages <= 100 and len(pdf) == size and pdf.startswith(b"%PDF-")
                 and pdf.rstrip().endswith(b"%%EOF"), "PDF envelope or log differs")
    return {"pages_reported": pages, **_pin(pdf)}


def _fls_inventory(work: Path, folder: Path, files: dict[str, Any]) -> dict[str, Any]:
    inputs: dict[str, Any] = {}
    outputs: set[str] = set()
    pwd = work
    for line in _decode(_read(folder / "document.fls")).splitlines():
        kind, _, name = line.partition(" ")
        if kind == "PWD":
            pwd = Path(name)
            host.require(pwd == work, "recorder cwd differs")
        elif kind in ("INPUT", "OUTPUT"):
            path = Path(os.path.abspath(pwd / name))
            if kind == "OUTPUT":
                host.require(path.parent == work and path.name in OUTPUTS + AUXILIARY,
                             "unexpected recorder output")
                outputs.add(str(path))
            elif str(path) not in inputs:
                if path.exists():
                    inputs[str(path)] = (_record(path) if path.is_file() and
                                         path.stat().st_size <= FILE_LIMIT else
                                         {"state": "NOT_HASHED_NONFILE_OR_OVER_LIMIT"})
                else:
                    inputs[str(path)] = {"state": "NOT_HASHED_ABSENT"}
    observed = {Path(path): value for path, value in inputs.items()}
    host.require(all(observed.get(work / name) == pin for name, pin in files.items())
                 and str(work / "document.pdf") in outputs, "recorder input/output coverage differs")
    return {"inputs": inputs, "outputs": sorted(outputs),
            "scope": "Observed FLS paths after pass; not an OS access audit"}


def _rerun(log: bytes) -> bool:
    return any(token in log.lower() for token in
               (b"rerun to get", b"rerun latex", b"label(s) may have changed",
                b"rerunfilecheck warning: file"))


def _passes(root: Path, request: dict[str, Any], job_name: str) -> dict[str, Any]:
    work = root / "work"
    compiler = Path(request["compiler"])
    for number in (1, 2):
        host.require(host.in_exact_job(job_name), "compiler worker lost Job")
        required = _verify_inputs(work, request)
        _binaries(compiler)
        _verify_resources(root, required)
        host.require(not any(os.path.lexists(work / name) for name in OUTPUTS),
                     "stale compiler output before pass")
        folder = root / f"pass_{number}"
        folder.mkdir()
        command = [str(compiler), *FLAGS, "document.tex"]
        _write(folder / "started.json", _json({"command": command,
               "composition": request["composition"], "compiler": COMPILER[1]}))
        rc = None
        started = time.monotonic()
        try:
            with (folder / "console.log").open("xb") as log:
                rc = subprocess.run(command, cwd=work, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT,
                                    timeout=60, check=False).returncode
        finally:
            _write(folder / "return.json", _json({"returncode": rc,
                   "elapsed_seconds": time.monotonic() - started}))
        host.require(rc == 0, "pdfLaTeX failed")
        _verify_inputs(work, request)
        receipt = _pdf_record(work)
        inventory = _fls_inventory(work, work, request["files"])
        rerun = _rerun(_read(work / "document.log"))
        # Retain the previous PDF/log/recorder, while keeping aux/out for the
        # native second pass. No stale PDF can satisfy a later pass.
        next_pass = rerun and number == 1
        for name in OUTPUTS + AUXILIARY:
            source = work / name
            if name in AUXILIARY and not os.path.lexists(source):
                continue
            pin = _record(source)
            target = folder / name
            if next_pass and name in OUTPUTS:
                source.rename(target)
            else:
                _write(target, _read(source))
            host.require(_record(target) == pin, "pass snapshot differs")
        _write(folder / "fls_inventory.json", _json(inventory))
        pins = {p.name: _record(p) for p in folder.iterdir()}
        _write(folder / "confirmed.json", _json({"pdf": receipt, "files": pins}))
        if not next_pass:
            return {**receipt, "passes": number, "rerun_requested_after_final": rerun}
    raise RuntimeError("unreachable compiler pass state")


def _worker(root: Path, name: str, pin: str) -> None:
    host.require_host()
    deadline = time.monotonic() + 30
    gate_path = root / "job_assigned.json"
    while not gate_path.is_file():
        host.require(time.monotonic() < deadline, "compiler Job gate absent")
        time.sleep(.05)
    gate = _load(gate_path)
    proof = host.gate_proof(gate, name, _code()["miktex_compiler.py"], "capture", host.in_exact_job)
    host.require(proof["worker_pid"] == gate["launcher_pid"], "compiler worker PID differs")
    raw = _read(root / "request.json")
    host.require(_sha(raw) == pin, "compiler request pin differs")
    request = json.loads(raw)
    host.require(request["contract"] == "r5.miktex.development.v1"
                 and request["code"] == _code()
                 and request["python"] == str(Path(sys.executable).absolute())
                 and request["python_pin"] == _record(Path(sys.executable).absolute()),
                 "compiler request/code/interpreter differs")
    required = _verify_inputs(root / "work", request)
    _write(root / "job_membership.json", _json(proof))
    _preflight(root, Path(request["compiler"]), required)
    result = _passes(root, request, name)
    _write(root / "worker_result.json", _json({"request": pin, **result}))


def _result(root: Path, request: dict[str, Any], request_pin: str, *,
            closed: bool = False) -> CompiledArtifact:
    work = root / "work"
    required = _verify_inputs(work, request)
    result = _load(root / "worker_result.json")
    passes = result["passes"]
    host.require(type(passes) is int and passes in (1, 2)
                 and result["request"] == request_pin
                 and not os.path.lexists(root / f"pass_{passes + 1}"), "compiler result binding differs")
    for number in range(1, passes + 1):
        folder = root / f"pass_{number}"
        confirmed = _load(folder / "confirmed.json")
        host.require(confirmed["files"] ==
                     {p.name: _record(p) for p in folder.iterdir() if p.name != "confirmed.json"}
                     and confirmed["pdf"] == _pdf_record(folder)
                     and _load(folder / "return.json")["returncode"] == 0
                     and _load(folder / "started.json") == {
                         "command": [request["compiler"], *FLAGS, "document.tex"],
                         "composition": request["composition"], "compiler": COMPILER[1]},
                     "compiler pass evidence differs")
        inventory = _load(folder / "fls_inventory.json")
        observed = {Path(path): value for path, value in inventory["inputs"].items()}
        host.require(all(observed.get(work / name) == pin for name, pin in request["files"].items())
                     and str(work / "document.pdf") in inventory["outputs"],
                     "recorder input/output coverage differs")
        if number < passes:
            host.require(_rerun(_read(folder / "document.log")), "unjustified second pass")
    final = root / f"pass_{passes}"
    receipt = _pdf_record(work)
    log = _read(work / "document.log")
    host.require(not re.search(rb"(?m)^Missing character:", log), "compiler missing glyph")
    rerun = _rerun(log)
    host.require(receipt == _pdf_record(final)
                 and all(_record(work / name) == _record(final / name) for name in OUTPUTS)
                 and (closed or _fls_inventory(work, work, request["files"]) ==
                      _load(final / "fls_inventory.json"))
                 and result == {"request": request_pin, **receipt, "passes": passes,
                                "rerun_requested_after_final": rerun}
                 and (passes == 2 or not rerun), "final compiler artifact differs")
    # A separately admitted closed report binds the original preflight and
    # pass inventories; do not re-observe external TeX resources after closure.
    if not closed:
        _verify_resources(root, required)
    # Derive categories only from the verified final log, including on readmission.
    warnings = tuple(code for prefix, code in (
        (rb"Overfull \hbox (", "OVERFULL_HBOX"),
        (rb"Overfull \vbox (", "OVERFULL_VBOX"),
        (b"Package sourcegroup Warning: Group ", "OVERSIZED_GROUP"),
    ) if log.startswith(prefix) or b"\n" + prefix in log)
    return CompiledArtifact(work / "document.pdf", receipt["sha256"], receipt["bytes"],
                            receipt["pages_reported"], passes, rerun, warnings)


def materialize(confirmed: str, composition: str, tex: bytes,
                assets: tuple[tuple[str, bytes], ...], root: Path,
                compiler: Path) -> CompiledArtifact:
    """Private effect shell. Caller supplies a separately authorized, pinned subject."""
    files = _input_files(confirmed, composition, tex, assets)
    host.require_host()
    host.require(root.is_absolute() and ".." not in root.parts, "absolute workspace required")
    host.plain(root.parent)
    _binaries(compiler)
    python = Path(sys.executable).absolute()
    request = {"contract": "r5.miktex.development.v1", "confirmed": confirmed,
               "composition": composition, "files": {name: _pin(data) for name, data in files},
               "compiler": str(compiler), "python": str(python), "python_pin": _record(python),
               "code": _code()}
    raw = _json(request)
    pin = _sha(raw)
    root.mkdir()  # exclusive; never reuse an existing invocation
    start = time.monotonic()
    report: dict[str, Any] = {"status": "STOPPED", "errors": [], "request": pin, "guard": {}}
    job: host.Job | None = None
    proc: subprocess.Popen[bytes] | None = None
    error: BaseException | None = None
    artifact: CompiledArtifact | None = None
    evidence: dict[str, dict[str, Any]] = {}
    try:
        _guard(root, start, report["guard"], active=False)
        host.offline(report["guard"])
        work = root / "work"
        work.mkdir()
        (work / "assets").mkdir()
        (root / "temp").mkdir()
        for name, data in files:
            _write(work / name, data)
        _write(root / "request.json", raw)
        _verify_inputs(work, request)
        _guard(root, start, report["guard"], active=False)
        with (root / "worker.log").open("xb") as log:
            job = host.Job()
            proc = subprocess.Popen([str(python), "-I", "-S", "-B", str(Path(__file__).absolute()),
                                     "--folder", str(root), "--job", job.name, "--pin", pin],
                                    cwd=root, env=_environment(root), stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            job.assign(proc)
            gate = {"job_name": job.name, "launcher_pid": proc.pid,
                    "helper_sha256": request["code"]["miktex_compiler.py"], "mode": "capture"}
            _write(root / "gate.tmp", _json(gate))
            (root / "gate.tmp").rename(root / "job_assigned.json")
            host.wait_worker(proc, lambda: _guard(root, start, report["guard"], active=True),
                             report["guard"])
            report["worker_returncode"] = proc.returncode
            report["active_processes_at_return"] = job.active()
            host.require(proc.returncode == 0 and report["active_processes_at_return"] == 0,
                         "compiler worker closure differs")
        proof = _load(root / "job_membership.json")
        host.verify_proof(proof, gate)
        host.require(proof["worker_pid"] == proc.pid and proof["parent_pid"] == os.getpid()
                     and _load(root / "job_assigned.json") == gate,
                     "compiler gate or process identity differs")
        host.require(_read(root / "request.json") == raw and request["code"] == _code(),
                     "compiler request or code changed")
        artifact = _result(root, request, pin)
        names = ("request.json", "job_assigned.json", "job_membership.json",
                 "worker.log", "preflight.json", "worker_result.json",
                 *(f"pass_{n}/confirmed.json" for n in range(1, artifact.passes + 1)))
        evidence = {name: _record(root / name) for name in names}
        _binaries(compiler)
        host.offline(report["guard"])
        _guard(root, start, report["guard"], active=False)
    except BaseException as exc:
        error = exc
    finally:
        host.close_worker(job, proc, report)
        if error is not None:
            report["errors"].append(str(error))
        if (artifact is not None and error is None and not report["errors"]
                and report.get("active_processes_before_close") == 0
                and report.get("job_closed") is True):
            try:
                host.require(evidence == {name: _record(root / name) for name in evidence}
                             and request["code"] == _code(),
                             "compilation evidence changed after closure")
                host.require(artifact == _result(root, request, pin), "artifact changed after closure")
                _guard(root, start, report["guard"], active=False)
                report["evidence"] = evidence
                report["status"] = "COMPILED_PENDING_REVIEW"
            except BaseException as exc:
                error = exc
                report["errors"].append(str(exc))
        _write(root / "supervision.json", _json(report))
    if error is not None:
        raise error
    if artifact is None or report["status"] != "COMPILED_PENDING_REVIEW":
        raise RuntimeError("compiler closure not verified")
    return artifact


# Exact physical producer of PR118 V2, not an open version compatibility rule.
_PR118_CODE = {
    "miktex_compiler.py": "a0b46b3be2324a09ab127a82bc40ab283cd1a0771182655ccd55c01a57b98fa8",
    "mineru_host.py": "5e77e3e4bdcc6636246fbcb3c6b04933e0ac5304f0f414df9525dbbbb3c2de83",
}


def readmit(confirmed: str, composition: str, tex: bytes,
            assets: tuple[tuple[str, bytes], ...], root: Path,
            report_pin: str) -> CompiledArtifact:
    """Read-only admission of a pinned normal closure at its original workspace."""
    files = _input_files(confirmed, composition, tex, assets)
    host.plain(root)
    raw_report = _read(root / "supervision.json")
    host.require(_sha(raw_report) == report_pin, "compilation report pin differs")
    report = json.loads(raw_report)
    normal = {"status": "COMPILED_PENDING_REVIEW", "errors": [],
              "worker_returncode": 0, "active_processes_at_return": 0,
              "active_processes_before_close": 0, "job_closed": True}
    host.require(isinstance(report, dict) and all(
        type(report.get(k)) is type(v) and report.get(k) == v for k, v in normal.items()),
        "compilation closure differs")
    raw = _read(root / "request.json")
    pin = _sha(raw)
    request = json.loads(raw)
    host.require(isinstance(request, dict)
                 and set(request) == {"contract", "confirmed", "composition", "files",
                                      "compiler", "python", "python_pin", "code"}
                 and raw == _json(request) and report["request"] == pin
                 and request["contract"] == "r5.miktex.development.v1"
                 and request["confirmed"] == confirmed and request["composition"] == composition
                 and request["files"] == {name: _pin(data) for name, data in files},
                 "closed compilation request differs")
    host.require(request["code"] == _PR118_CODE or request["code"] == _code(),
                 "closed compiler producer differs")
    evidence = report["evidence"]
    result = _load(root / "worker_result.json")
    passes = result["passes"]
    host.require(type(passes) is int and passes in (1, 2), "closed pass count differs")
    names = ("request.json", "job_assigned.json", "job_membership.json",
             "worker.log", "preflight.json", "worker_result.json",
             *(f"pass_{n}/confirmed.json" for n in range(1, passes + 1)))
    host.require(evidence == {name: _record(root / name) for name in names},
                 "closed compilation evidence differs")
    gate = _load(root / "job_assigned.json")
    proof = _load(root / "job_membership.json")
    host.verify_proof(proof, gate)
    host.require(gate["mode"] == "capture"
                 and gate["helper_sha256"] == request["code"]["miktex_compiler.py"]
                 and proof["worker_pid"] == gate["launcher_pid"], "closed compiler proof differs")
    return _result(root, request, pin, closed=True)


def publish_artifact(artifact: CompiledArtifact, root: Path, destination: Path) -> CompiledArtifact:
    """Transfer a readmitted artifact without replacing any existing file.

    The application caller must first readmit the independent closure.
    A filesystem without atomic hard-link creation fails explicitly.
    """
    host.require(destination.is_absolute() and ".." not in destination.parts
                 and destination.suffix.casefold() == ".pdf"
                 and not destination.is_relative_to(root), "invalid PDF destination")
    host.require(host.plain(destination.parent).is_dir(), "invalid PDF destination parent")
    raw = _read(artifact.pdf)
    host.require(_pin(raw) == {"bytes": artifact.size, "sha256": artifact.sha256},
                 "compiled artifact changed before transfer")
    if os.path.lexists(destination):
        host.require(_read(destination) == raw, "PDF destination already exists with different bytes")
        return replace(artifact, pdf=destination)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".r5-pdf-",
                                         suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, destination)  # atomic visibility, no replacement
    finally:
        if temporary is not None:
            temporary.unlink()
    return replace(artifact, pdf=destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", required=True, type=Path)
    parser.add_argument("--job", required=True)
    parser.add_argument("--pin", required=True)
    args = parser.parse_args()
    _worker(args.folder, args.job, args.pin)
