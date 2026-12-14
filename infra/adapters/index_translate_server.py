"""One residence of the pinned local T2 server, inside an assigned Job.

The parent owns aggregate guards, the Job and durable confirmation.
This module never grants authority or confirms a response.
"""
from collections.abc import Callable
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import time
from typing import Any

from infra.adapters import index_translate_runtime as runtime
from infra.adapters import mineru_host as host

RAM_INITIAL = 16362728896
FLAGS = (
    "--ctx-size", "4096", "--threads", "6", "--threads-batch", "6",
    "--n-gpu-layers", "0", "--device", "none", "--parallel", "1",
    "--load-mode", "auto", "--fit", "off", "--jinja", "--no-context-shift",
    "--no-cache-prompt", "--no-warmup", "--no-webui", "--predict", "2048",
    "--temp", "0", "--seed", "42", "--top-k", "0", "--top-p", "1",
    "--min-p", "0", "--repeat-penalty", "1", "--presence-penalty", "0",
    "--frequency-penalty", "0", "--dry-multiplier", "0", "--no-mmproj",
    "--chat-template-kwargs", '{"enable_thinking":false}', "--special",
)
PROCESS_QUERY = r"""$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); @(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^llama-(server|cli)\.exe$|^mineru.*\.exe$' -or ($_.Name -match '^python(w)?\.exe$' -and $_.CommandLine -match '(?i)mineru|r5_native_d14\.py') } | Select-Object ProcessId,Name) | ConvertTo-Json -Compress"""


def no_other_engines(report: dict[str, Any]) -> None:
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", PROCESS_QUERY],
                            capture_output=True, check=True, timeout=20)
    raw = result.stdout.decode("utf-8-sig").strip()
    found = json.loads(raw) if raw else []
    if isinstance(found, dict):
        found = [found]
    host.require(isinstance(found, list), "unexpected process inventory")
    report["identified_other_engines"] = found
    host.require(not found, "other identifiable inference engine running")


def _environment(binroot: Path, temp: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("LLAMA_", "GGML_", "HF_", "HUGGINGFACE_",
                                        "TRANSFORMERS_", "PYTHON"))
           and k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
               PATH=str(binroot) + os.pathsep + str(Path(os.environ["SystemRoot"]) / "System32"),
               TEMP=str(temp), TMP=str(temp))
    return env


def _port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run_server(
    resources: runtime.IndexTranslateResources, workspace: Path, job_name: str,
    report: dict[str, Any], check: Callable[[], None],
    consume: Callable[[int, str, Callable[[], None], Callable[[], None]], tuple[str, ...]],
) -> tuple[str, ...]:
    """Observe transports once, then stop. No retry or receipt writes."""
    host.require_host()
    host.require(host.in_exact_job(job_name), "worker not in exact Job")
    host.require("model_launch_attempted" not in report, "server residence already used")
    report.update(model_launch_attempted=False, server_stopped=False,
                  intentional_server_termination=False, server_returncode=None)
    host.require(host.plain(workspace).is_dir(), "invalid server workspace")

    def precheck() -> None:
        check()
        host.require(host.in_exact_job(job_name), "lost exact Job membership")

    def initial() -> None:
        precheck()
        ram, commit = host.memory()
        host.require(ram >= RAM_INITIAL and commit >= 512 * host.MIB, "initial memory guard")
        host.offline(report)
        no_other_engines(report)

    initial()
    runtime.verify_resources(resources, precheck)
    report.update(runtime_members_verified=52, model_verified={
        "path": str(resources.model), "bytes": runtime.MODEL_BYTES, "sha256": runtime.MODEL_SHA256})
    initial()
    temp = workspace / "temp"
    temp.mkdir()
    env = _environment(resources.binroot, temp)
    port, key = _port(), secrets.token_hex(24)
    command = [str(resources.binroot / "llama-server.exe"), "--model", str(resources.model),
               "--host", "127.0.0.1", "--port", str(port), "--api-key", key, *FLAGS]
    report["command"] = ["<redacted>" if value == key else value for value in command]
    proc: subprocess.Popen[bytes] | None = None
    stop_attempted = False

    def stop() -> None:
        nonlocal stop_attempted
        if proc is None or stop_attempted:
            return
        stop_attempted = True
        if proc.poll() is None:
            proc.terminate()
            report["intentional_server_termination"] = True
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            raise RuntimeError("server cleanup timeout") from None
        report["server_returncode"] = proc.returncode
        report["server_stopped"] = True

    with (workspace / "llama-server.log").open("xb") as log:
        try:
            precheck()
            report["model_launch_attempted"] = True
            proc = subprocess.Popen(command, cwd=resources.binroot, env=env, stdout=log,
                                    stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            report["server_pid"] = proc.pid
            launched = time.monotonic()
            while True:
                precheck()
                host.require(proc.poll() is None and time.monotonic() - launched < 300,
                             "server load failed or deadline")
                try:
                    status, data = runtime.request(port, key, "/health")
                except (OSError, http.client.HTTPException):
                    time.sleep(.5)
                    continue
                if status == 200:
                    host.require(data["status"] == "ok", "health differs")
                    break
                host.require(status == 503, "health HTTP differs")
                time.sleep(.5)
            report["load_seconds"] = time.monotonic() - launched
            host.offline(report)
            last_offline = time.monotonic()

            def live_check() -> None:
                nonlocal last_offline
                precheck()
                host.require(proc is not None and proc.poll() is None, "server lost")
                if time.monotonic() - last_offline >= 15:
                    host.offline(report)
                    last_offline = time.monotonic()

            live_check()
            observed = consume(port, key, live_check, stop)
            live_check()
        finally:
            stop()
    host.require(report["server_stopped"] is True and report["intentional_server_termination"] is True
                 and type(report["server_returncode"]) is int, "server did not close intentionally")
    return observed
