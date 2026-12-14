"""Residence lifecycle witnesses; no Windows processes, DLLs or server."""
from pathlib import Path

import pytest

from infra.adapters import index_translate_server as server
from infra.adapters import index_translate_runtime as runtime

pytestmark = pytest.mark.unit


class FakeProcess:
    pid = 101

    def __init__(self):
        self.returncode = None
        self.terminated = 0
        self.waited = 0

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated += 1
        self.returncode = 1

    def wait(self, timeout):
        assert timeout == 10
        self.waited += 1
        return self.returncode


@pytest.fixture
def residence(tmp_path, monkeypatch):
    resources = runtime.IndexTranslateResources(tmp_path, tmp_path / "model.gguf", tmp_path / "runtime.json")
    proc = FakeProcess()
    report, calls = {}, []
    monkeypatch.setattr(server.host, "require_host", lambda: None)
    monkeypatch.setattr(server.host, "in_exact_job", lambda name: name == "job")
    monkeypatch.setattr(server.host, "memory", lambda: (server.RAM_INITIAL, 512 * server.host.MIB))
    monkeypatch.setattr(server.host, "offline", lambda report: calls.append("offline"))
    monkeypatch.setattr(server, "no_other_engines", lambda report: calls.append("engines"))
    monkeypatch.setattr(runtime, "verify_resources", lambda r, check: (calls.append("pins"), check()))
    monkeypatch.setattr(server, "_port", lambda: 12345)
    monkeypatch.setattr(server.secrets, "token_hex", lambda n: "private-key")
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    monkeypatch.setenv("LLAMA_BAD", "1")
    monkeypatch.setenv("GGML_BAD", "1")
    monkeypatch.setenv("HTTP_PROXY", "ignored")
    monkeypatch.setattr(server.time, "sleep", lambda seconds: None)

    def launch(command, **kw):
        calls.append("launch")
        assert command == [str(tmp_path / "llama-server.exe"), "--model", str(resources.model),
                           "--host", "127.0.0.1", "--port", "12345", "--api-key", "private-key", *server.FLAGS]
        assert kw["cwd"] == tmp_path
        assert all(k not in kw["env"] for k in ("LLAMA_BAD", "GGML_BAD", "HTTP_PROXY"))
        assert kw["env"]["HF_HUB_OFFLINE"] == "1"
        assert kw["env"]["PATH"] == str(tmp_path) + server.os.pathsep + str(tmp_path / "System32")
        assert Path(kw["env"]["TEMP"]).is_dir()
        return proc

    monkeypatch.setattr(server.subprocess, "Popen", launch)
    monkeypatch.setattr(runtime, "request", lambda *args: (200, {"status": "ok"}))
    return resources, tmp_path, report, proc, calls


def test_one_residence_intentional_stop_and_redacted_command(residence, monkeypatch):
    resources, folder, report, proc, calls = residence
    health = iter([(503, {"status": "loading"}), (200, {"status": "ok"})])
    monkeypatch.setattr(runtime, "request", lambda *args: next(health))

    def consume(port, key, check, stop):
        assert port == 12345 and key == "private-key"
        assert proc.poll() is None
        check()
        calls.append("consume")
        return ("transport",)

    args = (resources, folder, "job", report, lambda: None, consume)
    assert server.run_server(*args) == ("transport",)
    assert calls == ["offline", "engines", "pins", "offline", "engines", "launch", "offline", "consume"]
    assert proc.terminated == proc.waited == 1
    assert report["server_stopped"] is report["intentional_server_termination"] is True
    assert report["server_returncode"] == 1
    assert "private-key" not in str(report)
    with pytest.raises(RuntimeError, match="already used"):
        server.run_server(*args)


@pytest.mark.parametrize("failure", ["job", "ram", "resources"])
def test_prelaunch_rejection(residence, monkeypatch, failure):
    resources, folder, report, proc, calls = residence
    job = "wrong" if failure == "job" else "job"
    if failure == "ram":
        monkeypatch.setattr(server.host, "memory", lambda: (1, 1))
    elif failure == "resources":
        def reject(*args):
            raise RuntimeError("resource mismatch")
        monkeypatch.setattr(runtime, "verify_resources", reject)
    with pytest.raises(RuntimeError):
        server.run_server(resources, folder, job, report, lambda: None,
                          lambda *a: pytest.fail("must not consume"))
    assert "launch" not in calls and proc.terminated == 0


@pytest.mark.parametrize("failure", ["health", "dispatch", "spontaneous", "early_stop", "cleanup"])
def test_failure_never_returns_observed_transports(residence, monkeypatch, failure):
    resources, folder, report, proc, calls = residence
    if failure == "health":
        monkeypatch.setattr(runtime, "request", lambda *args: (500, {}))
    elif failure == "cleanup":
        def timeout(timeout):
            raise server.subprocess.TimeoutExpired(["private-key"], timeout)
        monkeypatch.setattr(proc, "wait", timeout)

    def consume(port, key, check, stop):
        if failure == "dispatch":
            stop()
            raise RuntimeError("dispatch failure")
        if failure == "spontaneous":
            proc.returncode = 0
        if failure == "early_stop":
            stop()
        return ("transport",)

    with pytest.raises(RuntimeError) as exc:
        server.run_server(resources, folder, "job", report, lambda: None, consume)
    assert "private-key" not in str(exc.value)
    assert calls.count("launch") == 1
    assert proc.terminated == (0 if failure == "spontaneous" else 1)
    assert proc.waited == (0 if failure == "cleanup" else 1)
    assert report["server_stopped"] is (failure != "cleanup")
