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
