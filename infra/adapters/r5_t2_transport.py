"""Focal T2 transport; adapted from the accredited R3 SSE/monitor contract.

The caller owns physical supervision and authority. No retry or server launch.
"""
import hashlib
import http.client
import io
import json
import ntpath
from pathlib import Path
import threading
import time
from collections.abc import Callable

MIB = 1024 * 1024
LIMIT = 570
SETTINGS = ("n_predict", "temperature", "seed", "top_k", "top_p", "min_p",
            "repeat_penalty", "presence_penalty", "frequency_penalty",
            "dry_multiplier", "ignore_eos", "stop", "stream")


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError("[R5-T2-TRANSPORT] " + reason)


def send_once(port: int, key: str, body: bytes, target: Path,
              check: Callable[[], None], stop: Callable[[], None]) -> None:
    """Write the exact admitted bytes once; return only on complete HTTP 200 SSE."""
    require(type(port) is int and 0 < port <= 65535 and bool(key), "invalid local endpoint")
    check()
    errors: list[BaseException] = []
    done = threading.Event()
    started = time.monotonic()

    def receive() -> None:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=LIMIT)
        try:
            with target.open("xb") as stream:
                conn.request("POST", "/completion", body=body,
                             headers={"Authorization": "Bearer " + key,
                                      "Content-Type": "application/json"})
                response = conn.getresponse()
                if response.status != 200 or "text/event-stream" not in response.getheader("Content-Type", ""):
                    stream.write(response.read(2 * MIB))
                    raise ValueError("unexpected completion transport")
                size = 0
                while line := response.readline(2 * MIB + 1):
                    size += len(line)
                    require(size <= 16 * MIB and len(line) <= 2 * MIB, "SSE size guard")
                    stream.write(line)
                    stream.flush()
        except BaseException as exc:
            errors.append(exc)
        finally:
            try:
                conn.close()
            finally:
                done.set()

    thread = threading.Thread(target=receive, daemon=True)
    thread.start()
    try:
        while not done.wait(.25):
            check()
            require(time.monotonic() - started < LIMIT, "request deadline")
        check()
        require(time.monotonic() - started < LIMIT, "request deadline")
        if errors:
            raise RuntimeError("completion transport failed") from errors[0]
    except BaseException:
        try:
            stop()
        finally:
            done.wait(5)
        raise


def parse_response(raw: bytes, body: bytes, prompt: bytes, model: str) -> str:
    """Reparse all bytes. Exact token coverage only; no scientific adjudication."""
    require(0 < len(raw) <= 16 * MIB, "invalid stream size")
    request = json.loads(body)
    input_count = len(request["prompt"])
    pieces: list[str] = []
    ids: list[int] = []
    final = None
    done = False
    for line in io.BytesIO(raw):
        require(line.endswith(b"\n") and len(line) <= 2 * MIB, "invalid SSE line")
        if not line.strip() or line.startswith(b":"):
            continue
        require(line.startswith(b"data:"), "unexpected SSE frame")
        payload = line[5:].strip()
        if payload == b"[DONE]":
            require(final is not None and not done, "unexpected DONE")
            done = True
            continue
        require(final is None and not done, "data after terminal")
        event = json.loads(payload)
        require(isinstance(event, dict) and "error" not in event, "invalid SSE event")
        require(type(event.get("index")) is int and event["index"] == 0, "unexpected index")
        if event.get("stop") is True:
            final = event
            require(event.get("content") == "" and event.get("tokens") == [], "terminal payload")
            continue
        delta, tokens = event.get("content"), event.get("tokens")
        if not isinstance(delta, str) or not isinstance(tokens, list):
            raise ValueError("[R5-T2-TRANSPORT] invalid delta")
        require(event.get("stop") is False and len(tokens) == 1
                and type(tokens[0]) is int and 0 <= tokens[0] < 248320,
                "invalid delta")
        ids.extend(tokens)
        pieces.append(delta)
        require(type(event.get("tokens_predicted")) is int
                and event["tokens_predicted"] == len(ids)
                and type(event.get("tokens_evaluated")) is int
                and event["tokens_evaluated"] == input_count and len(ids) <= 2048,
                "nonexact streaming counters")
    require(isinstance(final, dict), "missing terminal")
    if final is None:
        raise ValueError("missing terminal")
    settings = final["generation_settings"]
    require(all(settings.get(k) == request[k] for k in SETTINGS), "effective parameter mismatch")
    require(final["id_slot"] == 0 and final["truncated"] is False
            and final["stop_type"] == "eos" and final["stopping_word"] == "<|im_end|>"
            and bool(ids) and ids[-1] == 248046, "terminal contract mismatch")
    require(type(final["tokens_predicted"]) is int and final["tokens_predicted"] == len(ids)
            and type(final["tokens_evaluated"]) is int and final["tokens_evaluated"] == input_count,
            "terminal counters mismatch")
    timings = final["timings"]
    require(timings["predicted_n"] == len(ids) and timings["prompt_n"] == input_count
            and timings["cache_n"] == 0, "timing/cache counters mismatch")
    require(final["prompt"].encode("utf-8") == prompt
            and ntpath.normcase(ntpath.normpath(final["model"])) ==
            ntpath.normcase(ntpath.normpath(model)), "prompt/model mismatch")
    result = "".join(pieces)
    require(bool(result.strip()) and "\ufffd" not in result, "invalid response text")
    return result


def stream_sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()
