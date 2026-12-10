"""Native route contract: real Python orchestration, simulated OS and compiler only.

No native subprocess, installation, network access, or physical evidence.
"""
from dataclasses import replace
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from apps import document_compilation as custody
from apps.lab.r5_t2_preparation import sha
from core.chunking.protected_unit import identity
from infra.adapters import r5_miktex as native
from infra.adapters import r5_miktex_worker as worker
from infra.adapters import r5_windows_job as win
from tests.unit.test_r5_document_compilation import subject, pdf_bytes, success, forbidden

pytestmark = pytest.mark.unit
PIN = native.PIN
JOB_NAME = "Local\\R5-Compile-" + "a" * 32

# Synthetic help in the observed PR114 B V2 declaration format (not a command list).
# Keep independent of worker.FLAGS so missing/changed declarations cannot self-validate.
HELP_TEXT = (
    b"Usage: pdflatex [OPTION...] [COMMAND...]\r\n"
    b"      -disable-installer              Disable the package installer.\r\n"
    b"      -disable-write18                Disable shell escape.\r\n"
    b"      -dont-parse-first-line          Do not parse first line options.\r\n"
    b"      -halt-on-error                  Stop after the first error.\r\n"
    b"      -interaction=MODE               Set the interaction mode.\r\n"
    b"      -record-package-usages=FILE     Enable the package usage recorder.\r\n"
    b"      -recorder                       Turn on the file name recorder.\r\n"
)


@pytest.fixture
def composition(subject):
    tex = b"\\documentclass[11pt,a4paper]{article}\n\\begin{document}Text\\end{document}\n"
    digest = identity({"contract": "r5.recovered-composition.v1",
                       "confirmed_input": subject.confirmed_input_digest, "tex": sha(tex),
                       "assets": [(n, sha(b)) for n, b in subject.assets]})
    return replace(subject, tex=tex, composition_digest=digest)


@pytest.fixture
def simulated(tmp_path, monkeypatch):
    """Exercise real launcher, gate, worker, pass loop, and evidence verification."""
    parent = os.getpid()
    child = parent + 100
    exe = tmp_path / "pdflatex.exe"
    exe.write_bytes(b"synthetic compiler")
    finder = exe.with_name("findtexmf.exe")
    finder.write_bytes(b"synthetic finder")
    resource_dir = tmp_path / "resources"
    resource_dir.mkdir()
    for name in set(worker.BASE + sum(worker.SIZE.values(), ())):
        (resource_dir / name).write_bytes(b"synthetic resource")
    actual_sha = win.sha
    state = SimpleNamespace(events=[], returns=[0], reruns=[False],
                            query_count=0, pass_count=0, job=None,
                            missing=None, fail_assignment=False, bad_membership=False,
                            active_after_return=0, compiler_pin=PIN)

    def hash_file(path):
        return state.compiler_pin if path == exe else actual_sha(path)

    def query(cmd, work):
        assert state.job.assigned and not state.job.closed
        assert (work / "native_evidence" / "membership.json").exists()
        assert "--must-exist" not in cmd
        state.query_count += 1
        if cmd == [str(exe), "--version"]:
            return 0, b"MiKTeX-pdfTeX 4.21 (MiKTeX 25.4)"
        if cmd == [str(exe), "--help"]:
            return 0, HELP_TEXT
        assert cmd[0] == str(finder)
        path = resource_dir / cmd[1]
        if path.is_file() and cmd[1] != state.missing:
            return 0, str(path).encode()
        return 1, b""

    def run(cmd, *, cwd, stdin, stdout, stderr, timeout, check):
        assert state.job.assigned and not state.job.closed
        assert cmd == [str(exe), *worker.FLAGS, "document.tex"]
        assert timeout == 60 and not check
        i = state.pass_count
        state.pass_count += 1
        rc = state.returns[i]
        if rc == 0:
            data = pdf_bytes()
            (cwd / "document.pdf").write_bytes(data)
            log = f"Output written on document.pdf (1 page, {len(data)} bytes).\n"
            if state.reruns[i]:
                log += "Rerun to get cross-references right.\n"
            (cwd / "document.log").write_text(log, encoding="utf-8")
            (cwd / "document.fls").write_text(
                "PWD " + str(cwd) + "\nINPUT document.tex\nOUTPUT document.pdf\n", encoding="utf-8")
            (cwd / "packages.txt").write_bytes(b"article\n")
        else:
            (cwd / "document.log").write_bytes(b"synthetic failed compilation")
        return SimpleNamespace(returncode=rc)

    class FakeJob:
        name = JOB_NAME

        def __init__(self):
            self.assigned = False
            self.closed = False
            state.job = self
            state.events.append("create")

        def assign(self, proc):
            assert not (proc.cwd / "native_evidence" / "gate.json").exists()
            state.events.append("assign")
            if state.fail_assignment:
                raise RuntimeError("synthetic assignment failure")
            self.assigned = True

        def active(self):
            return state.active_after_return

        def peak(self):
            return 1234

        def close(self):
            self.closed = True
            state.events.append("close")

    class FakeProcess:
        pid = child

        def __init__(self, cmd, *, cwd, env, stdin, stdout, stderr, creationflags):
            self.cmd = cmd
            self.cwd = cwd
            self.returncode = None
            assert cmd[1:5] == ["-I", "-B", "-u", "-c"]
            assert env["TEMP"] == str(cwd / "temp")
            state.events.append("spawn")

        def poll(self):
            if self.returncode is not None:
                return self.returncode
            if state.job.closed:
                self.returncode = 1
                return self.returncode
            assert state.job.assigned
            state.events.append("worker")
            try:
                with monkeypatch.context() as patch:
                    patch.setattr(os, "getpid", lambda: child)
                    patch.setattr(os, "getppid", lambda: parent)
                    worker.worker(self.cwd, self.cmd[8], self.cmd[9],
                                  self.cmd[10], self.cmd[11], int(self.cmd[12]))
                self.returncode = 0
            except RuntimeError as exc:
                print(f"Simulated worker failed: {exc}")
                self.returncode = 1
            return self.returncode

        def wait(self, timeout):
            assert state.job.closed
            self.returncode = 1
            return self.returncode

        def kill(self):
            self.returncode = 1

    monkeypatch.setattr(worker, "host", lambda: None)
    monkeypatch.setattr(worker, "compiler", lambda: exe)
    monkeypatch.setattr(win, "sha", hash_file)
    monkeypatch.setattr(win, "Job", FakeJob)
    monkeypatch.setattr(win, "in_exact_job",
                        lambda name: name == JOB_NAME and state.job.assigned and not state.bad_membership)
    monkeypatch.setattr(win, "memory", lambda: (8*native.GIB, native.GIB))
    monkeypatch.setattr(native.shutil, "disk_usage", lambda path: SimpleNamespace(free=20*native.GIB))
    monkeypatch.setattr(worker, "query", query)
    monkeypatch.setattr(worker.subprocess, "run", run)
    monkeypatch.setattr(native.subprocess, "Popen", FakeProcess)
    monkeypatch.setattr(native.subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    return state


def compile_native(composition, **kwargs):
    return custody.compile_miktex_or_recover(composition, PIN, **kwargs)


def generation(composition):
    key = identity({"contract": native.NATIVE_CONTRACT, "composition": composition.composition_digest,
                    "compiler": PIN})
    return Path.home() / custody.ROOT_NAME / custody.AUTHORITY_NAME / key


@pytest.mark.parametrize("reruns", [[False], [True, False], [True, True]])
def test_native_passes_and_read_only_recovery(composition, simulated, monkeypatch, reruns):
    simulated.returns = [0] * len(reruns)
    simulated.reruns = reruns
    result = compile_native(composition, offline_confirmed=True)
    assert result.state == "COMPILED_PENDING_REVIEW"
    assert simulated.pass_count == len(reruns)
    assert simulated.events == ["create", "spawn", "assign", "worker", "close"]
    evidence = generation(composition) / "1/work/native_evidence"
    assert result.evidence_sha256 == sha((evidence / "manifest.json").read_bytes())
    outcome = json.loads((evidence / "outcome.json").read_bytes())
    assert outcome["rerun_requested_after_final"] is reruns[-1]
    before = {p: p.read_bytes() for p in generation(composition).rglob("*") if p.is_file()}
    monkeypatch.setattr(native, "authorize", forbidden)
    monkeypatch.setattr(native, "supervise_miktex", forbidden)
    assert compile_native(composition) == result
    assert before == {p: p.read_bytes() for p in generation(composition).rglob("*") if p.is_file()}


def test_offline_required_before_attempt(composition, simulated):
    with pytest.raises(RuntimeError, match="offline"):
        compile_native(composition)
    assert not (generation(composition) / "1").exists()
    assert simulated.events == []
    assert compile_native(composition, offline_confirmed=True).attempt == 1


def test_development_receipt_is_not_native(composition, simulated):
    dev = custody.compile_or_recover(composition, PIN, success)
    assert dev.evidence_sha256 is None
    with pytest.raises(RuntimeError, match="offline"):
        compile_native(composition)
    result = compile_native(composition, offline_confirmed=True)
    assert dev.compilation_digest != result.compilation_digest
    assert simulated.pass_count == 1


@pytest.mark.parametrize("failure", ["assignment", "membership", "resource", "active"])
def test_unknown_closure_blocks_replay(composition, simulated, monkeypatch, failure):
    if failure == "assignment":
        simulated.fail_assignment = True
    elif failure == "membership":
        simulated.bad_membership = True
    elif failure == "resource":
        simulated.missing = "article.cls"
    else:
        simulated.active_after_return = 1
    with pytest.raises(RuntimeError):
        compile_native(composition, offline_confirmed=True)
    assert simulated.job.closed
    assert simulated.pass_count == (1 if failure == "active" else 0)
    assert not (generation(composition) / "1/receipt.json").exists()
    monkeypatch.setattr(native, "authorize", forbidden)
    monkeypatch.setattr(native, "supervise_miktex", forbidden)
    with pytest.raises(ValueError, match="uncertain"):
        compile_native(composition, retake=True, offline_confirmed=True)


def test_native_failed_closed_and_retake(composition, simulated, monkeypatch):
    simulated.returns = [1, 0]
    simulated.reruns = [False, False]
    failure = compile_native(composition, offline_confirmed=True)
    assert failure.state == "FAILED_CLOSED" and failure.pdf_path is None
    assert compile_native(composition) == failure
    recovered = compile_native(composition, offline_confirmed=True, retake=True)
    assert recovered.attempt == 2 and recovered.state == "COMPILED_PENDING_REVIEW"
    assert simulated.pass_count == 2
    monkeypatch.setattr(native, "supervise_miktex", forbidden)
    assert compile_native(composition) == recovered


@pytest.mark.parametrize("name", ["manifest.json", "gate.json", "worker.py", "job.json",
                                  "preflight.json", "pass_1/document.fls",
                                  "pass_1/confirmed.json", "outcome.json"])
@pytest.mark.parametrize("missing", [False, True])
def test_native_evidence_tamper_blocks_recovery(composition, simulated, monkeypatch, name, missing):
    compile_native(composition, offline_confirmed=True)
    path = generation(composition) / "1/work/native_evidence" / name
    if missing:
        path.unlink()
    else:
        path.write_bytes(b"{}")
    monkeypatch.setattr(native, "authorize", forbidden)
    monkeypatch.setattr(native, "supervise_miktex", forbidden)
    with pytest.raises((ValueError, RuntimeError, OSError)):
        compile_native(composition, retake=True)


def test_unmanifested_native_file_rejected(composition, simulated):
    compile_native(composition, offline_confirmed=True)
    (generation(composition) / "1/work/native_evidence/extra").write_bytes(b"extra")
    with pytest.raises(RuntimeError, match="Unexpected native evidence"):
        compile_native(composition)


@pytest.mark.parametrize("size", [10, 11, 12])
def test_resource_selection(size):
    actual = worker.resources(f"\\documentclass[{size}pt,a4paper]{{article}}\n".encode())
    assert set(actual) == set(worker.BASE + worker.SIZE[size])
    assert f"size{size}.clo" in actual and len(actual) == len(set(actual))


@pytest.mark.parametrize("tex", [b"no class", b"\\documentclass[9pt]{article}\n",
                                 b"\\documentclass[11pt]{book}\n"])
def test_reject_unknown_document_class(tex):
    with pytest.raises(RuntimeError, match="Unsupported document class"):
        worker.resources(tex)


def test_help_requires_flag_declarations():
    worker.validate_help(HELP_TEXT)
    with pytest.raises(RuntimeError, match="Required compiler flags"):
        worker.validate_help("\n".join(worker.FLAGS).encode())
    for flag in worker.FLAGS:
        name = flag.split("=")[0].encode()
        assert name in HELP_TEXT
        with pytest.raises(RuntimeError, match="Required compiler flags"):
            worker.validate_help(HELP_TEXT.replace(name, b"mention " + name))


def test_native_guard_rejects_memory_before_worker(composition, simulated, monkeypatch):
    monkeypatch.setattr(win, "memory", lambda: (1, native.GIB))
    with pytest.raises(RuntimeError, match="Memory reserve"):
        compile_native(composition, offline_confirmed=True)
    assert simulated.events == []
    assert not (generation(composition) / "1/receipt.json").exists()


def test_native_compiler_mismatch_before_attempt(composition, simulated):
    simulated.compiler_pin = "c" * 64
    with pytest.raises(RuntimeError, match="Compiler identity"):
        compile_native(composition, offline_confirmed=True)
    assert not (generation(composition) / "1").exists()
    assert simulated.events == []
