"""Isolated MiKTeX worker, adapted from the PR114 B V2 instrument.

No native command before the assigned Job gate. No installation or dispatch.
"""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import time

from infra.adapters import r5_windows_job as win

PIN = "37659e30ba4537584b6418de22ce310247128edbc1481fc97fd9b24260f11caf"
MIB = 1024**2
GIB = 1024*MIB
FLAGS = ("-disable-installer", "-disable-write18", "-dont-parse-first-line",
         "-halt-on-error", "-interaction=nonstopmode", "-recorder",
         "-record-package-usages=packages.txt")
BASE = ("article.cls", "fontenc.sty", "inputenc.sty", "geometry.sty", "amsmath.sty",
        "amssymb.sty", "graphicx.sty", "hyperref.sty", "t1cmr.fd", "cmr10.tfm",
        "cmmi10.tfm", "cmsy10.tfm", "msbm10.tfm", "cm-super-t1.map", "cm-super-ts1.map",
        "cm-super-t1.enc", "cm-super-ts1.enc", "sfrm1095.pfb", "sfrm0900.pfb",
        "sfrm0700.pfb", "sfrm1000.pfb", "sfbx1200.pfb", "sfti0900.pfb", "sftt0900.pfb",
        "glyphtounicode.tex", "babel.sty", "spanish.ldf", "hyph-es.tex")
SIZE = {
    10: ("size10.clo", "sfrm0800.pfb", "sfti0800.pfb", "sfbx1200.pfb", "sftt0800.pfb"),
    11: ("size11.clo", "sfbx1728.pfb", "sfbx1440.pfb", "sfbx1095.pfb"),
    12: ("size12.clo", "sfrm1200.pfb", "sfrm1095.pfb", "sfti1000.pfb", "sfbx1440.pfb", "sftt1000.pfb"),
}
OUTPUTS = ("document.log", "document.fls", "document.aux", "document.out", "document.pdf", "packages.txt")


def durable(path: Path, obj: object) -> None:
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())


def record(path: Path) -> dict[str, object]:
    path = win.plain(path)
    win.require(path.is_file() and path.stat().st_size <= 64*MIB, "Invalid evidence file")
    return {"bytes": path.stat().st_size, "sha256": win.sha(path)}


def compiler() -> Path:
    return win.plain(Path.home() / "AppData/Local/Programs/MiKTeX/miktex/bin/x64/pdflatex.exe")


def host() -> None:
    win.require(os.name == "nt" and sys.version_info[:3] == (3, 11, 9)
                and struct.calcsize("P") == 8 and platform.machine().lower() in ("amd64", "x86_64"),
                "Expected Windows Python 3.11.9 x64")


def resources(tex: bytes) -> tuple[str, ...]:
    matches = re.findall(rb"(?m)^\\documentclass\[(10|11|12)pt(?:,[a-z0-9]+)*\]\{article\}$", tex)
    win.require(len(matches) == 1, "Unsupported document class or font size")
    return tuple(dict.fromkeys(BASE + SIZE[int(matches[0])]))


def validate_help(raw: bytes) -> None:
    options = set(re.findall(rb"^\s+-{1,2}([a-z][a-z0-9-]*)(?=[= \t\r\n]|$)", raw, re.M))
    win.require(all(f.split("=")[0].lstrip("-").encode() in options for f in FLAGS),
                "Required compiler flags absent")


def query(cmd: list[str], work: Path) -> tuple[int, bytes]:
    p = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=10, check=False)
    if p.stderr:
        print(p.stderr.decode("utf-8", errors="replace"), flush=True)
    return p.returncode, p.stdout


def decode_path(raw: bytes) -> str:
    try:
        return raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        return raw.decode("mbcs").strip()


def preflight(work: Path, evidence: Path, pin: str) -> None:
    exe = compiler()
    win.require(win.sha(exe) == pin == PIN, "Compiler binary changed")
    rc, version = query([str(exe), "--version"], work)
    (evidence / "version.log").write_bytes(version)
    win.require(rc == 0 and b"MiKTeX-pdfTeX 4.21 (MiKTeX 25.4)" in version, "Unexpected MiKTeX version")
    rc, helptext = query([str(exe), "--help"], work)
    (evidence / "help.log").write_bytes(helptext)
    win.require(rc == 0, "Compiler help failed")
    validate_help(helptext)
    finder = win.plain(exe.with_name("findtexmf.exe"))
    found: dict[str, object] = {}
    candidates: dict[str, object] = {}
    for name in resources((work / "document.tex").read_bytes()):
        rc, raw = query([str(finder), name], work)
        win.require(rc == 0 and bool(raw.strip()), "Missing TeX resource " + name)
        p = Path(decode_path(raw))
        win.require(p.is_absolute() and p.name.casefold() == name.casefold(), "Invalid resource " + name)
        found[name] = {"path": str(p), **record(p)}
    for name in ("ecrm1095.tfm", "ecrm1095.mf", "ecrm1000.tfm", "ecrm1000.mf", "sfrm1095.pfb"):
        rc, raw = query([str(finder), name], work)
        if rc == 0 and raw.strip():
            p = Path(decode_path(raw))
            win.require(p.is_absolute() and p.name.casefold() == name.casefold(), "Invalid font " + name)
            candidates[name] = {"path": str(p), **record(p)}
    win.require(any(n.startswith("ecrm1095.") for n in candidates) or "sfrm1095.pfb" in candidates,
                "T1 main font resource unavailable")
    durable(evidence / "preflight.json", {"compiler": {"path": str(exe), **record(exe)},
            "finder": {"path": str(finder), **record(finder)}, "resources": found,
            "font_candidates": candidates, "flags": FLAGS,
            "network": "OWNER_DISCONNECTED_REQUIRED"})


def inputs(work: Path) -> dict[str, object]:
    return {"document.tex": record(work / "document.tex"),
            **{p.relative_to(work).as_posix(): record(p) for p in sorted((work / "assets").iterdir())}}


def copy_pass(work: Path, folder: Path) -> None:
    for name in OUTPUTS:
        p = work / name
        if p.exists():
            expected = record(p)
            with p.open("rb") as src, (folder / name).open("xb") as dst:
                shutil.copyfileobj(src, dst)
            win.require(record(folder / name) == expected, "Output copy mismatch")


def pdf_receipt(folder: Path) -> dict[str, object]:
    p = folder / "document.pdf"
    info = record(p)
    matches = re.findall(rb"Output written on\s+document\.pdf\s+\((\d+) pages?,\s*(\d+) bytes\)",
                         (folder / "document.log").read_bytes())
    win.require(len(matches) == 1, "PDF output log missing/ambiguous")
    pages, size = map(int, matches[0])
    win.require(0 < pages <= 100 and size == info["bytes"] and size > 0, "PDF log size/page mismatch")
    with p.open("rb") as f:
        win.require(f.read(5) == b"%PDF-", "Invalid PDF header")
        f.seek(max(0, size-1024))
        win.require(f.read().rstrip().endswith(b"%%EOF"), "Invalid PDF EOF")
    win.require((folder / "document.fls").is_file() and (folder / "packages.txt").is_file(),
                "Recorder or package inventory absent")
    return {"pages": pages, **info}


def inventory_fls(work: Path, folder: Path) -> None:
    seen: dict[str, object] = {}
    outputs: list[str] = []
    pwd = work
    for line in decode_path((folder / "document.fls").read_bytes()).splitlines():
        kind, sep, name = line.partition(" ")
        if not sep:
            continue
        if kind == "PWD":
            pwd = Path(name)
        elif kind in ("INPUT", "OUTPUT"):
            p = Path(name)
            p = p if p.is_absolute() else pwd / p
            k = str(p)
            if kind == "OUTPUT":
                outputs.append(k)
            elif k not in seen:
                seen[k] = record(p) if p.is_file() and p.stat().st_size <= 64*MIB else {
                    "state": "NOT_HASHED_ABSENT_OR_OVER_LIMIT"}
    durable(folder / "fls_inventory.json", {"inputs": seen, "outputs": outputs,
                                            "scope": "FLS observation; not OS access audit"})


def rerun_needed(log: bytes) -> bool:
    return any(t in log.lower() for t in (b"rerun to get", b"rerun latex",
               b"label(s) may have changed", b"rerunfilecheck warning: file"))


def worker(work: Path, name: str, pin: str, source_pin: str, helper_pin: str, parent: int) -> None:
    host()
    evidence = work / "native_evidence"
    gate_path = evidence / "gate.json"
    deadline = time.monotonic()+30
    while not gate_path.is_file():
        win.require(time.monotonic() < deadline, "Job gate deadline")
        time.sleep(.05)
    gate = json.loads(win.plain(gate_path).read_text(encoding="utf-8"))
    win.require(os.getppid() == parent and win.sha(Path(__file__)) == source_pin
                and win.sha(Path(win.__file__)) == helper_pin, "Worker source/parent differs")
    win.verify_gate(gate, name, source_pin, helper_pin, pin, parent, os.getpid())
    win.require(win.in_exact_job(name), "Worker not in assigned Job")
    durable(evidence / "membership.json", dict(gate, exact_job_member=True))
    expected = json.loads((evidence / "inputs.json").read_text(encoding="utf-8"))
    win.require(inputs(work) == expected, "Staged inputs changed")
    preflight(work, evidence, pin)
    cmd = [str(compiler()), *FLAGS, "document.tex"]
    for i in (1, 2):
        folder = evidence / f"pass_{i}"
        folder.mkdir()
        win.require(win.sha(compiler()) == pin and inputs(work) == expected, "Compiler or input drift")
        durable(folder / "started.json", {"command": cmd, "inputs": expected, "compiler": pin})
        start = time.monotonic()
        rc = None
        try:
            with (folder / "console.log").open("xb") as f:
                rc = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=f,
                                    stderr=subprocess.STDOUT, timeout=60, check=False).returncode
        finally:
            durable(folder / "return.json", {"returncode": rc, "elapsed_seconds": time.monotonic()-start})
            copy_pass(work, folder)
        win.require(inputs(work) == expected and win.sha(compiler()) == pin, "Compiler or input drift")
        if rc != 0:
            durable(evidence / "outcome.json", {"returncode": rc, "passes": i, "pdf_sha256": None,
                     "pdf_bytes": None, "pages": None, "rerun_requested_after_final": False})
            return
        receipt = pdf_receipt(folder)
        win.require(record(work / "document.pdf") == record(folder / "document.pdf"), "Final PDF differs")
        inventory_fls(work, folder)
        durable(folder / "confirmed.json", receipt)
        rerun = rerun_needed((folder / "document.log").read_bytes())
        if not rerun or i == 2:
            durable(evidence / "outcome.json", {"returncode": 0, "passes": i,
                     "pdf_sha256": receipt["sha256"], "pdf_bytes": receipt["bytes"],
                     "pages": receipt["pages"], "rerun_requested_after_final": rerun})
            return


if __name__ == "__main__":
    if len(sys.argv) != 7:
        raise SystemExit("Invalid isolated worker arguments")
    worker(Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4],
           sys.argv[5], int(sys.argv[6]))
