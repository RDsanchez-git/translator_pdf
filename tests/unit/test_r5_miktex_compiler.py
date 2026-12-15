"""Synthetic compiler/host test doubles; never invoke real native tools."""
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from core.chunking.protected_unit import identity
from infra.adapters import miktex_compiler as c

pytestmark = pytest.mark.unit


def subject():
    confirmed = "a" * 64
    tex = b"synthetic TeX"
    data = b"\xff\xd8\xffsynthetic\xff\xd9"
    assets = (("assets/" + c._sha(data) + ".jpg", data),)
    composition = identity({"contract": "r5.recovered-composition.v1",
                            "confirmed_input": confirmed, "tex": c._sha(tex),
                            "assets": [(name, c._sha(blob)) for name, blob in assets]})
    return confirmed, composition, tex, assets


@pytest.fixture
def staged(tmp_path, monkeypatch):
    root = tmp_path / "invocation"
    root.mkdir()
    work = root / "work"
    (work / "assets").mkdir(parents=True)
    (root / "temp").mkdir()
    confirmed, composition, tex, assets = subject()
    files = c._input_files(confirmed, composition, tex, assets)
    for name, raw in files:
        c._write(work / name, raw)
    request = {"confirmed": confirmed, "composition": composition,
               "compiler": str(tmp_path / "pdflatex.exe"),
               "files": {name: c._pin(raw) for name, raw in files}}
    monkeypatch.setattr(c, "_binaries", lambda path: None)
    monkeypatch.setattr(c, "_verify_resources", lambda path: None)
    monkeypatch.setattr(c.host, "in_exact_job", lambda name: True)
    return root, request


def synthetic_run(root, request, monkeypatch, warnings, *, fail=False, timeout=False):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        assert command == [request["compiler"], *c.FLAGS, "document.tex"]
        assert kwargs["cwd"] == root / "work" and kwargs["stdin"] == subprocess.DEVNULL
        assert kwargs["timeout"] == 60
        if timeout:
            raise subprocess.TimeoutExpired(command, 60)
        if fail:
            return SimpleNamespace(returncode=1)
        work = root / "work"
        pdf = b"%PDF-1.5\nsynthetic\n%%EOF\n"
        (work / "document.pdf").write_bytes(pdf)
        log = f"Output written on document.pdf (1 page, {len(pdf)} bytes)\n"
        if warnings[len(calls) - 1]:
            log += "LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.\n"
        (work / "document.log").write_text(log, encoding="utf-8")
        fls = "PWD " + str(work) + "\n" + "".join("INPUT " + name + "\n" for name in request["files"])
        (work / "document.fls").write_text(fls + "OUTPUT document.pdf\n", encoding="utf-8")
        (work / "packages.txt").write_text("synthetic", encoding="utf-8")
        (work / "document.aux").write_text("auxiliary", encoding="utf-8")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(c.subprocess, "run", run)
    return calls


@pytest.mark.parametrize("warnings", [(False,), (True, False), (True, True)])
def test_passes_and_retained_result(staged, monkeypatch, warnings):
    root, request = staged
    calls = synthetic_run(root, request, monkeypatch, warnings)
    result = c._passes(root, request, "test")
    c._write(root / "worker_result.json", c._json({"request": "pin", **result}))
    artifact = c._result(root, request, "pin")
    assert len(calls) == artifact.passes == len(warnings)
    assert artifact.rerun_requested_after_final is warnings[-1]
    assert artifact.sha256 == c._sha(artifact.pdf.read_bytes())
    assert not (root / "pass_3").exists()


@pytest.mark.parametrize("timeout", [False, True])
def test_failed_pass_is_not_retried(staged, monkeypatch, timeout):
    root, request = staged
    calls = synthetic_run(root, request, monkeypatch, (), fail=not timeout, timeout=timeout)
    with pytest.raises((RuntimeError, subprocess.TimeoutExpired)):
        c._passes(root, request, "test")
    assert len(calls) == 1
    assert (root / "pass_1/started.json").exists()
    assert (root / "pass_1/return.json").exists()
    assert not (root / "pass_1/confirmed.json").exists()
    assert not (root / "pass_2").exists()


@pytest.mark.parametrize("name", ["document.pdf", "document.log", "document.fls",
                                 "pass_1/confirmed.json", "worker_result.json"])
def test_tampering_rejected(staged, monkeypatch, name):
    root, request = staged
    synthetic_run(root, request, monkeypatch, (False,))
    result = c._passes(root, request, "test")
    c._write(root / "worker_result.json", c._json({"request": "pin", **result}))
    path = root / name if "/" in name or name == "worker_result.json" else root / "work" / name
    path.write_bytes(b"{}")
    with pytest.raises((RuntimeError, KeyError, ValueError)):
        c._result(root, request, "pin")


def test_missing_job_prevents_compilation(staged, monkeypatch):
    root, request = staged
    monkeypatch.setattr(c.host, "in_exact_job", lambda name: False)
    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: pytest.fail("native call"))
    with pytest.raises(RuntimeError, match="lost Job"):
        c._passes(root, request, "test")


def test_stale_pdf_prevents_compilation(staged, monkeypatch):
    root, request = staged
    (root / "work/document.pdf").write_bytes(b"stale")
    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: pytest.fail("native call"))
    with pytest.raises(RuntimeError, match="stale"):
        c._passes(root, request, "test")


def test_help_requires_declarations():
    helptext = "\n".join("  " + flag for flag in c.FLAGS).encode()
    c._validate_help(helptext)
    with pytest.raises(RuntimeError, match="flags"):
        c._validate_help(helptext.replace(b"  -disable-installer", b"mentions -disable-installer"))


def test_missing_preflight_resource(staged, monkeypatch):
    root, request = staged
    calls = []

    def query(root, label, command):
        calls.append(command)
        if label == "version":
            return 0, b"MiKTeX-pdfTeX 4.21 (MiKTeX 25.4)"
        if label == "help":
            return 0, "\n".join("  " + flag for flag in c.FLAGS).encode()
        return 1, b""

    monkeypatch.setattr(c, "_query", query)
    with pytest.raises(RuntimeError, match="missing TeX resource"):
        c._preflight(root, Path(request["compiler"]))
    assert len(calls) == 3
    assert all("--must-exist" not in call for call in calls)


def test_binary_pin_mismatch(tmp_path):
    path = tmp_path / "pdflatex.exe"
    path.write_bytes(b"wrong")
    with pytest.raises(RuntimeError, match="binary identity"):
        c._binary(path, c.COMPILER)


def test_exclusive_workspace(tmp_path, monkeypatch):
    root = tmp_path / "existing"
    root.mkdir()
    marker = root / "marker"
    marker.write_bytes(b"preserve")
    monkeypatch.setattr(c.host, "require_host", lambda: None)
    monkeypatch.setattr(c, "_binaries", lambda path: None)
    # A real regular interpreter is needed by the admission path; CI may use a symlink.
    python = tmp_path / "python.exe"
    python.write_bytes(b"synthetic interpreter")
    monkeypatch.setattr(c.sys, "executable", str(python))
    with pytest.raises(FileExistsError):
        c.materialize(*subject(), root, tmp_path / "pdflatex.exe")
    assert marker.read_bytes() == b"preserve"


def test_offline_rejection_before_worker(tmp_path, monkeypatch):
    root = tmp_path / "new"
    python = tmp_path / "python.exe"
    python.write_bytes(b"synthetic interpreter")
    monkeypatch.setattr(c.sys, "executable", str(python))
    monkeypatch.setattr(c.host, "require_host", lambda: None)
    monkeypatch.setattr(c, "_binaries", lambda path: None)
    monkeypatch.setattr(c, "_guard", lambda *a, **k: None)

    def reject(report):
        raise RuntimeError("external network active")

    monkeypatch.setattr(c.host, "offline", reject)
    monkeypatch.setattr(c.host, "Job", lambda: pytest.fail("Job created"))
    with pytest.raises(RuntimeError, match="network"):
        c.materialize(*subject(), root, tmp_path / "pdflatex.exe")
    assert json.loads((root / "supervision.json").read_bytes())["status"] == "STOPPED"
    assert not (root / "work").exists()


@pytest.mark.parametrize("fault", [None, "assign", "proof", "active", "close", "changed"])
def test_supervised_materialization_closure(tmp_path, monkeypatch, fault):
    """Exercise the actual parent and pass shell with synthetic OS operations."""
    import os

    root = tmp_path / "new"
    python = tmp_path / "python.exe"
    python.write_bytes(b"synthetic interpreter")
    monkeypatch.setattr(c.sys, "executable", str(python))
    monkeypatch.setattr(c.host, "require_host", lambda: None)
    monkeypatch.setattr(c.host, "in_exact_job", lambda name: True)
    monkeypatch.setattr(c, "_binaries", lambda path: None)
    monkeypatch.setattr(c, "_verify_resources", lambda path: None)
    monkeypatch.setattr(c, "_guard", lambda *a, **k: None)
    monkeypatch.setattr(c.host, "offline", lambda report: None)
    events = []
    native_calls = []
    name = "Local\\R5-extraction-" + "a" * 32

    class Job:
        def __init__(self):
            self.name = name

        def assign(self, proc):
            assert not (root / "job_assigned.json").exists()
            events.append("assign")
            if fault == "assign":
                raise RuntimeError("synthetic assignment failure")

        def active(self):
            return int(fault == "active")

        def peak(self):
            return 0

        def close(self):
            events.append("close")
            if fault == "close":
                raise RuntimeError("synthetic close failure")
            if fault == "changed":
                (root / "worker.log").write_bytes(b"changed after validation")

    class Process:
        pid = 123
        returncode = None

        def poll(self):
            if self.returncode is None and (root / "job_assigned.json").exists():
                gate = c._load(root / "job_assigned.json")
                request_raw = c._read(root / "request.json")
                request = json.loads(request_raw)
                proof = dict(gate, worker_pid=self.pid,
                             parent_pid=os.getpid() + int(fault == "proof"),
                             exact_job_member=True)
                c._write(root / "job_membership.json", c._json(proof))
                c._write(root / "preflight.json", b"{}")
                calls = synthetic_run(root, request, monkeypatch, (False,))
                result = c._passes(root, request, name)
                native_calls.extend(calls)
                c._write(root / "worker_result.json", c._json({
                    "request": c._sha(request_raw), **result}))
                self.returncode = 0
            return self.returncode

        def kill(self):
            events.append("kill")
            self.returncode = -1

        def wait(self, timeout):
            assert self.returncode is not None
            return self.returncode

    monkeypatch.setattr(c.host, "Job", Job)
    monkeypatch.setattr(c.subprocess, "Popen", lambda *a, **k: Process())
    if fault is None:
        artifact = c.materialize(*subject(), root, tmp_path / "pdflatex.exe")
        report = c._load(root / "supervision.json")
        assert artifact.sha256 == c._sha(artifact.pdf.read_bytes())
        assert report["status"] == "COMPILED_PENDING_REVIEW"
        assert report["job_closed"] is True and report["active_processes_before_close"] == 0
        assert report["evidence"]["worker_result.json"] == c._record(root / "worker_result.json")
    else:
        with pytest.raises(RuntimeError):
            c.materialize(*subject(), root, tmp_path / "pdflatex.exe")
        assert c._load(root / "supervision.json")["status"] == "STOPPED"
    assert events.count("assign") == events.count("close") == 1
    assert len(native_calls) == (0 if fault == "assign" else 1)
    assert not (root / "pass_2").exists()


def test_preflight_binary_record_tampered(tmp_path):
    c._write(tmp_path / "preflight.json", c._json({
        "compiler": {"bytes": c.COMPILER[0], "sha256": "0" * 64},
        "finder": {"bytes": c.FINDER[0], "sha256": c.FINDER[1]},
        "resources": {name: {} for name in c.RESOURCES},
        "flags": c.FLAGS, "font_candidates": {},
    }))
    with pytest.raises(RuntimeError, match="preflight inventory"):
        c._verify_resources(tmp_path)


@pytest.mark.parametrize("missing_overlap", [False, True])
def test_complete_preflight_queries_each_resource_once(tmp_path, monkeypatch, missing_overlap):
    root = tmp_path / "invocation"
    (root / "work").mkdir(parents=True)
    directory = tmp_path / "resources"
    directory.mkdir()
    compiler = directory / "pdflatex.exe"
    finder = directory / "findtexmf.exe"
    compiler.write_bytes(b"synthetic compiler")
    finder.write_bytes(b"synthetic finder")
    monkeypatch.setattr(c, "COMPILER", (compiler.stat().st_size, c.host.sha(compiler)))
    monkeypatch.setattr(c, "FINDER", (finder.stat().st_size, c.host.sha(finder)))
    for name in set(c.RESOURCES + c.FONT_CANDIDATES):
        (directory / name).write_bytes(name.encode())
    calls = []

    def run(command, **kwargs):
        label = command[-1]
        calls.append(label)
        assert kwargs["timeout"] == 10
        if label == "--version":
            raw = b"MiKTeX-pdfTeX 4.21 (MiKTeX 25.4)"
        elif label == "--help":
            raw = "\n".join("  " + flag for flag in c.FLAGS).encode()
        elif missing_overlap and label == "sfrm1095.pfb":
            return SimpleNamespace(returncode=1)
        else:
            assert command[0] == str(finder)
            raw = str(directory / label).encode()
        kwargs["stdout"].write(raw)
        return SimpleNamespace(returncode=0)

    # Exercise real _query and its exclusive file creation, not a query stub.
    monkeypatch.setattr(c.subprocess, "run", run)
    if missing_overlap:
        with pytest.raises(RuntimeError, match="missing TeX resource sfrm1095.pfb"):
            c._preflight(root, compiler)
        assert not (root / "preflight.json").exists()
        assert calls.count("sfrm1095.pfb") == 1
        return
    c._preflight(root, compiler)
    expected = list(dict.fromkeys(c.RESOURCES + c.FONT_CANDIDATES))
    assert calls == ["--version", "--help", *expected]
    assert len(calls) == len(set(calls))
    assert len(list((root / "queries").iterdir())) == 2 * len(calls)
    data = c._load(root / "preflight.json")
    assert set(data["resources"]) == set(c.RESOURCES)
    assert set(data["font_candidates"]) == set(c.FONT_CANDIDATES)
    assert data["resources"]["sfrm1095.pfb"] == data["font_candidates"]["sfrm1095.pfb"]
    c._verify_resources(root)
    data["font_candidates"]["sfrm1095.pfb"]["sha256"] = "0" * 64
    (root / "preflight.json").write_bytes(c._json(data))
    with pytest.raises(RuntimeError, match="overlapping font evidence"):
        c._verify_resources(root)
