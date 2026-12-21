"""Focal T2 transport; native JSON delivery and read-only legacy SSE.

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
# Effective EOG IDs of the pinned T2 vocabulary, DC-04 §8.5.
EOG_IDS = frozenset((248044, 248046, 248063, 248064, 248065))
SETTINGS = ("n_predict", "temperature", "seed", "top_k", "top_p", "min_p",
            "repeat_penalty", "presence_penalty", "frequency_penalty",
            "dry_multiplier", "ignore_eos", "stop", "stream")


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError("[R5-T2-TRANSPORT] " + reason)


def send_once(port: int, key: str, body: bytes, target: Path,
              check: Callable[[], None], stop: Callable[[], None]) -> None:
    """Write the exact admitted bytes once; return only on complete HTTP 200 JSON."""
    require(type(port) is int and 0 < port <= 65535 and bool(key), "invalid local endpoint")
    request = json.loads(body)
    require(request.get("stream") is False and request.get("return_tokens") is True,
            "only native JSON with token IDs may be sent")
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
                types = response.headers.get_all("Content-Type", [])
                if (response.status != 200 or len(types) != 1
                        or types[0].split(";", 1)[0].strip().lower() != "application/json"
                        or response.getheader("Content-Encoding", "identity") != "identity"):
                    stream.write(response.read(2 * MIB))
                    raise ValueError("unexpected completion transport")
                headers = response.getheaders()
                encodings = [v.lower() for k, v in headers if k.lower() == "transfer-encoding"]
                lengths = [v for k, v in headers if k.lower() == "content-length"]
                expected_size: int | None = None
                if encodings:
                    require(encodings == ["chunked"] and not lengths and response.chunked,
                            "unsupported HTTP framing")
                else:
                    require(len(lengths) == 1 and lengths[0].isascii() and lengths[0].isdecimal(),
                            "unsupported HTTP framing")
                    expected_size = int(lengths[0])
                    require(0 < expected_size <= 16 * MIB and response.length == expected_size,
                            "invalid HTTP body length")
                size = 0
                # readline()/peek() can hide an incomplete chunked terminator.
                # Bounded read1() retains the standard decoder's IncompleteRead.
                while data := response.read1(64 * 1024):
                    size += len(data)
                    require(size <= 16 * MIB, "JSON size guard")
                    stream.write(data)
                    stream.flush()
                require(expected_size is None or size == expected_size, "incomplete HTTP body")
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


def _legacy_sse(raw: bytes, input_count: int) -> tuple[dict, list[int], str]:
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
    return final, ids, "".join(pieces)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def _invalid_constant(value: str) -> None:
    raise ValueError("invalid JSON constant " + value)


def parse_response(raw: bytes, body: bytes, prompt: bytes, model: str) -> str:
    """The admitted request fixes the format. Never retry a failed parse as another format."""
    require(0 < len(raw) <= 16 * MIB, "invalid response size")
    request = json.loads(body)
    input_count = len(request["prompt"])
    if request["stream"] is True:
        final, ids, result = _legacy_sse(raw, input_count)
    else:
        require(request["stream"] is False and request["return_tokens"] is True, "invalid JSON request")
        final = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid_constant)
        require(isinstance(final, dict) and "error" not in final and final.get("stop") is True
                and type(final.get("index")) is int and final["index"] == 0, "invalid JSON terminal")
        ids, result = final.get("tokens"), final.get("content")
        if not isinstance(result, str) or not isinstance(ids, list):
            raise ValueError("[R5-T2-TRANSPORT] invalid JSON payload")
        require(0 < len(ids) <= min(2048, request["n_predict"])
                and all(type(t) is int and 0 <= t < 248320 for t in ids), "invalid JSON payload")
        result.encode("utf-8")  # Reject lone escaped surrogates.
    settings = final["generation_settings"]
    require(isinstance(settings, dict) and all(settings.get(k) == request[k]
            and isinstance(settings[k], bool) == isinstance(request[k], bool) for k in SETTINGS), "effective parameter mismatch")
    require(type(final["id_slot"]) is int and final["id_slot"] == 0 and final["truncated"] is False
            and final["stop_type"] == "eos" and final["stopping_word"] == "<|im_end|>"
            and bool(ids) and ids[-1] == 248046, "terminal contract mismatch")
    require(not EOG_IDS.intersection(ids[:-1]), "premature EOG token")
    require(type(final["tokens_predicted"]) is int and final["tokens_predicted"] == len(ids)
            and type(final["tokens_evaluated"]) is int and final["tokens_evaluated"] == input_count,
            "terminal counters mismatch")
    timings = final["timings"]
    require(isinstance(timings, dict) and all(type(timings.get(k)) is int
            for k in ("predicted_n", "prompt_n", "cache_n"))
            and timings["predicted_n"] == len(ids) and timings["prompt_n"] == input_count
            and timings["cache_n"] == 0, "timing/cache counters mismatch")
    require(isinstance(final.get("prompt"), str) and isinstance(final.get("model"), str)
            and final["prompt"].encode("utf-8") == prompt
            and ntpath.normcase(ntpath.normpath(final["model"])) ==
            ntpath.normcase(ntpath.normpath(model)), "prompt/model mismatch")
    require(bool(result.strip()) and "\ufffd" not in result, "invalid response text")
    return result


def stream_sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()
