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
    monkeypatch.setattr(c, "_verify_resources", lambda path, required: None)
    monkeypatch.setattr(c.host, "in_exact_job", lambda name: True)
    return root, request


def synthetic_run(root, request, monkeypatch, warnings, *, fail=False, timeout=False, diagnostic=""):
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
        (work / "document.log").write_text(log + diagnostic, encoding="utf-8")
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
    assert artifact.layout_warnings == ()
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
    monkeypatch.setattr(c, "_verify_resources", lambda path, required: None)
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


def closed_dossier(staged, monkeypatch, producer="current"):
    root, request = staged
    code = c._code() if producer == "current" else dict(c._PR118_CODE)
    if producer == "unknown":
        code["miktex_compiler.py"] = "0" * 64
    request.update(contract="r5.miktex.development.v1", code=code,
                   python=str(root.parent / "python.exe"),
                   python_pin=c._pin(b"synthetic interpreter"))
    raw = c._json(request)
    pin = c._sha(raw)
    c._write(root / "request.json", raw)
    gate = {"job_name": "Local\\R5-extraction-" + "a" * 32, "launcher_pid": 123,
            "helper_sha256": code["miktex_compiler.py"], "mode": "capture"}
    c._write(root / "job_assigned.json", c._json(gate))
    c._write(root / "job_membership.json", c._json(dict(
        gate, worker_pid=123, parent_pid=456, exact_job_member=True)))
    c._write(root / "worker.log", b"synthetic worker")
    c._write(root / "preflight.json", b"synthetic preflight, host mocked")
    calls = synthetic_run(root, request, monkeypatch, (True, False))
    result = c._passes(root, request, gate["job_name"])
    c._write(root / "worker_result.json", c._json({"request": pin, **result}))
    names = ("request.json", "job_assigned.json", "job_membership.json",
             "worker.log", "preflight.json", "worker_result.json",
             "pass_1/confirmed.json", "pass_2/confirmed.json")
    report = {"status": "COMPILED_PENDING_REVIEW", "errors": [], "request": pin,
              "worker_returncode": 0, "active_processes_at_return": 0,
              "active_processes_before_close": 0, "job_closed": True,
              "evidence": {name: c._record(root / name) for name in names}}

    def forbidden(*args, **kwargs):
        pytest.fail("closed compilation must not launch or observe live resources")

    monkeypatch.setattr(c, "_verify_resources", forbidden)
    monkeypatch.setattr(c, "_fls_inventory", forbidden)
    monkeypatch.setattr(c, "_binaries", forbidden)
    monkeypatch.setattr(c.subprocess, "run", forbidden)
    monkeypatch.setattr(c.subprocess, "Popen", forbidden)
    assert len(calls) == 2
    return root, report


def seal_report(root, report):
    raw = c._json(report)
    (root / "supervision.json").write_bytes(raw)
    return c._sha(raw)


def dossier_snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("producer", ["current", "historical"])
def test_readmit_closed_compilation(staged, monkeypatch, producer):
    root, report = closed_dossier(staged, monkeypatch, producer)
    pin = seal_report(root, report)
    before = dossier_snapshot(root)
    artifact = c.readmit(*subject(), root, pin)
    assert artifact.passes == 2 and artifact.pages_reported == 1
    assert artifact.sha256 == c._sha(artifact.pdf.read_bytes())
    assert artifact == c.readmit(*subject(), root, pin)
    assert dossier_snapshot(root) == before


@pytest.mark.parametrize("fault", ["pin", "composition", "stopped", "boolean", "inventory",
                                  "proof", "pdf", "unknown", "request", "receipt"])
def test_readmit_rejects_invalid_closure(staged, monkeypatch, fault):
    root, report = closed_dossier(staged, monkeypatch,
                                  "unknown" if fault == "unknown" else "current")
    args = subject()
    if fault == "composition":
        confirmed, _, tex, assets = args
        tex += b" changed"
        composition = identity({"contract": "r5.recovered-composition.v1",
                                "confirmed_input": confirmed, "tex": c._sha(tex),
                                "assets": [(name, c._sha(blob)) for name, blob in assets]})
        args = confirmed, composition, tex, assets
    elif fault == "stopped":
        report["status"] = "STOPPED"
    elif fault == "boolean":
        report["worker_returncode"] = False
    elif fault == "inventory":
        del report["evidence"]["preflight.json"]
    elif fault == "proof":
        path = root / "job_membership.json"
        proof = c._load(path)
        proof["worker_pid"] = 999
        path.write_bytes(c._json(proof))
        report["evidence"]["job_membership.json"] = c._record(path)
    elif fault == "pdf":
        (root / "work/document.pdf").write_bytes(b"changed")
    elif fault == "request":
        report["request"] = "0" * 64
    elif fault == "receipt":
        (root / "pass_2/confirmed.json").unlink()
    pin = seal_report(root, report)
    before = dossier_snapshot(root)
    with pytest.raises((RuntimeError, ValueError, OSError)):
        c.readmit(*args, root, "0" * 64 if fault == "pin" else pin)
    assert dossier_snapshot(root) == before


@pytest.mark.parametrize("fault", [None, "conflict", "link", "inside", "changed"])
def test_publish_readmitted_bytes(staged, monkeypatch, fault):
    root, report = closed_dossier(staged, monkeypatch)
    artifact = c.readmit(*subject(), root, seal_report(root, report))
    destination = root.parent / "translated.pdf"
    if fault == "conflict":
        destination.write_bytes(b"existing PDF")
    elif fault == "link":
        def fail_link(*args, **kwargs):
            raise OSError("unsupported filesystem")
        monkeypatch.setattr(c.os, "link", fail_link)
    elif fault == "inside":
        destination = root / "translated.pdf"
    elif fault == "changed":
        artifact.pdf.write_bytes(b"changed after readmission")
    before = dossier_snapshot(root)
    if fault is None:
        delivered = c.publish_artifact(artifact, root, destination)
        assert delivered.pdf == destination and destination.read_bytes() == artifact.pdf.read_bytes()
        monkeypatch.setattr(c.tempfile, "NamedTemporaryFile",
                            lambda *a, **k: pytest.fail("identical output must not be rewritten"))
        assert c.publish_artifact(artifact, root, destination) == delivered
    else:
        with pytest.raises((RuntimeError, OSError)):
            c.publish_artifact(artifact, root, destination)
        if fault == "conflict":
            assert destination.read_bytes() == b"existing PDF"
        else:
            assert not destination.exists()
    assert dossier_snapshot(root) == before
    assert not tuple(root.parent.glob(".r5-pdf-*.tmp"))


def _forbid_closed_effects(patch):
    def forbidden(*args, **kwargs):
        pytest.fail("closed PDF delivery must not compile or observe live resources")

    for name in ("materialize", "_worker", "_passes", "_preflight",
                 "_verify_resources", "_fls_inventory", "_binaries"):
        patch.setattr(c, name, forbidden)
    patch.setattr(c.subprocess, "run", forbidden)
    patch.setattr(c.subprocess, "Popen", forbidden)


def _publication_child(root, pin, phase):
    import os

    root = Path(root)
    destination = root.parent / "translated.pdf"
    link = os.link
    with pytest.MonkeyPatch.context() as patch:
        _forbid_closed_effects(patch)
        artifact = c.readmit(*subject(), root, pin)
        raw = artifact.pdf.read_bytes()

        def interrupt(source, target):
            assert target == destination and source.read_bytes() == raw
            assert not target.exists()
            if phase == "after":
                link(source, target)
                assert target.read_bytes() == raw
            else:
                assert phase == "before"
            os._exit(73)

        patch.setattr(os, "link", interrupt)
        c.publish_artifact(artifact, root, destination)
    raise AssertionError("publication returned instead of terminating")


def _file_identity(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


@pytest.mark.parametrize("phase", ["before", "after"])
def test_abrupt_pdf_publication_recovers_closed_bytes(staged, monkeypatch, phase):
    import sys

    # Restore the fixture's subprocess seams before launching the single
    # authorized Python witness; no native tool is launched in either process.
    with pytest.MonkeyPatch.context() as seal:
        root, report = closed_dossier(staged, seal)
        pin = seal_report(root, report)
    before = dossier_snapshot(root)
    raw = before["work/document.pdf"]
    destination = root.parent / "translated.pdf"
    assert not destination.exists()
    assert not tuple(root.parent.glob(".r5-pdf-*.tmp"))
    child = subprocess.run(
        [sys.executable, "-c",
         "import runpy,sys; runpy.run_path(sys.argv[1])['_publication_child'](*sys.argv[2:])",
         str(Path(__file__).resolve()), str(root), pin, phase],
        cwd=Path(__file__).resolve().parents[2], capture_output=True, timeout=30, check=False,
    )
    assert child.returncode == 73, (child.stdout, child.stderr)
    assert dossier_snapshot(root) == before
    abandoned, = root.parent.glob(".r5-pdf-*.tmp")
    assert abandoned.read_bytes() == raw
    abandoned_identity = _file_identity(abandoned)

    _forbid_closed_effects(monkeypatch)
    artifact = c.readmit(*subject(), root, pin)
    assert artifact.sha256 == c._sha(raw) and artifact.size == len(raw)

    def forbidden_write(*args, **kwargs):
        pytest.fail("already published bytes must not be written again")

    if phase == "before":
        assert not destination.exists()
        delivered = c.publish_artifact(artifact, root, destination)
    else:
        assert destination.read_bytes() == raw
        original_identity = _file_identity(destination)
        monkeypatch.setattr(c.tempfile, "NamedTemporaryFile", forbidden_write)
        monkeypatch.setattr(c.os, "link", forbidden_write)
        delivered = c.publish_artifact(artifact, root, destination)
        assert _file_identity(destination) == original_identity
    assert delivered.pdf == destination and destination.read_bytes() == raw
    assert delivered.sha256 == artifact.sha256 and delivered.size == artifact.size
    delivered_identity = _file_identity(destination)
    monkeypatch.setattr(c.tempfile, "NamedTemporaryFile", forbidden_write)
    monkeypatch.setattr(c.os, "link", forbidden_write)
    assert c.publish_artifact(c.readmit(*subject(), root, pin), root, destination) == delivered
    assert _file_identity(destination) == delivered_identity
    conflict = root.parent / "conflict.pdf"
    conflict.write_bytes(b"different existing bytes")
    conflict_identity = _file_identity(conflict)
    with pytest.raises(RuntimeError, match="different bytes"):
        c.publish_artifact(artifact, root, conflict)
    assert conflict.read_bytes() == b"different existing bytes"
    assert _file_identity(conflict) == conflict_identity
    assert tuple(root.parent.glob(".r5-pdf-*.tmp")) == (abandoned,)
    assert abandoned.read_bytes() == raw and _file_identity(abandoned) == abandoned_identity
    assert dossier_snapshot(root) == before


@pytest.mark.parametrize("closed", [False, True])
def test_missing_character_blocks_acceptance_even_with_valid_pdf(staged, monkeypatch, closed):
    root, request = staged
    calls = synthetic_run(root, request, monkeypatch, (False,),
                          diagnostic="Missing character: There is no X in font test!\n")
    result = c._passes(root, request, "test")
    c._write(root / "worker_result.json", c._json({"request": "pin", **result}))
    with pytest.raises(RuntimeError, match="compiler missing glyph"):
        c._result(root, request, "pin", closed=closed)
    assert len(calls) == 1


@pytest.mark.parametrize("closed", [False, True])
def test_layout_warnings_survive_readmission_without_log_text(staged, monkeypatch, closed):
    root, request = staged
    diagnostic = ("Underfull \\hbox (badness 10000) in paragraph\n"
                  "Overfull \\hbox (12.3pt too wide) private text\n" * 2
                  + "Overfull \\vbox (2.0pt too high) detected\n"
                  + "Package sourcegroup Warning: Group /pages/0/blocks/4 exceeds page body\n")
    synthetic_run(root, request, monkeypatch, (False,), diagnostic=diagnostic)
    result = c._passes(root, request, "test")
    c._write(root / "worker_result.json", c._json({"request": "pin", **result}))
    artifact = c._result(root, request, "pin", closed=closed)
    assert artifact.layout_warnings == ("OVERFULL_HBOX", "OVERFULL_VBOX", "OVERSIZED_GROUP")


def test_class_inventory_follows_the_generated_preamble():
    assert c._class_resources(rb"\documentclass[11pt,a4paper]{article}") == c.RESOURCES
    book = c._class_resources(b"% preamble\n" + rb"\documentclass[11pt,a4paper,oneside,openany]{book}")
    assert set(book) == (set(c.RESOURCES) - {"article.cls"}) | {"book.cls"}
