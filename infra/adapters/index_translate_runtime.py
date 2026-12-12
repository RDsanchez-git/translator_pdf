"""Pinned Index-Translate runtime admission and non-generative loopback probes.

No process launch, download, generation or confirmation. The supervised caller
owns process identity and authority, and must keep the admitted resources fixed.
"""
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import http.client
import json
import ntpath
from pathlib import Path, PureWindowsPath
import re
import struct
from typing import Any

from infra.adapters.mineru_host import plain, require

MODEL_SHA256 = "21c65d2f8402ee03cb90135b29d8b9eceba7d6ed4ef680c8fcede2def77b5184"
MODEL_BYTES = 9786060224
RUNTIME_MANIFEST_SHA256 = "01333e624a61413b2f986d71ca27c6ef87a2ff728f98347aa28adfb0449e00c1"
TEMPLATE_SHA256 = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
MIB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class IndexTranslateResources:
    binroot: Path
    model: Path
    runtime_manifest: Path

    def __post_init__(self) -> None:
        require(all(p.is_absolute() and ".." not in p.parts
                    for p in (self.binroot, self.model, self.runtime_manifest)),
                "absolute non-traversing resource paths required")


def _object(raw: bytes) -> dict[str, Any]:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def constant(value: str) -> None:
        raise ValueError("invalid JSON constant: " + value)

    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    require(isinstance(value, dict), "expected JSON object")
    return value


def _verify_file(path: Path, size: int, digest: str, check: Callable[[], None]) -> None:
    require(plain(path).is_file() and path.stat().st_size == size,
            "resource size mismatch: " + path.name)
    check()
    hashed = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        while block := stream.read(8 * MIB):
            count += len(block)
            hashed.update(block)
            check()
    require(count == size and hashed.hexdigest() == digest, "resource digest mismatch: " + path.name)


def _amd64(path: Path) -> None:
    with plain(path).open("rb") as stream:
        require(stream.read(2) == b"MZ", "missing PE header")
        stream.seek(0x3c)
        raw = stream.read(4)
        require(len(raw) == 4, "invalid PE offset")
        offset = struct.unpack("<I", raw)[0]
        require(0x40 <= offset and offset + 26 <= path.stat().st_size, "invalid PE offset")
        stream.seek(offset)
        require(stream.read(6) == b"PE\0\0\x64\x86", "not AMD64 PE")
        stream.seek(offset + 24)
        require(stream.read(2) == b"\x0b\x02", "not PE32+")


def verify_resources(resources: IndexTranslateResources, check: Callable[[], None]) -> None:
    """Recheck all 52 runtime members and the complete GGUF before native use."""
    check()
    manifest = plain(resources.runtime_manifest)
    require(manifest.is_file() and 0 < manifest.stat().st_size <= MIB, "runtime manifest size")
    raw = manifest.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == RUNTIME_MANIFEST_SHA256, "runtime manifest pin differs")
    data = _object(raw)
    records = data["extracted_verified"]
    require(data["status"] == "RUNTIME_IDENTITY_INPUTS_OK" and data["errors"] == []
            and isinstance(records, list) and len(records) == 52, "runtime manifest differs")
    expected: dict[str, tuple[int, str]] = {}
    for row in records:
        name, size, digest = row["name"], row["bytes"], row["sha256"]
        require(isinstance(name, str) and bool(name), "invalid runtime member")
        w = PureWindowsPath(name)
        require(len(w.parts) == 1 and not w.drive and not w.root and name == w.name
                and name not in (".", "..") and ":" not in name and not w.is_reserved()
                and not name.endswith((" ", ".")) and name.lower() not in expected,
                "unsafe or duplicate runtime member")
        require(type(size) is int and size > 0 and isinstance(digest, str)
                and re.fullmatch(r"[0-9a-f]{64}", digest) is not None, "invalid runtime member pin")
        expected[name.lower()] = (size, digest)
    require(sum(size for size, _ in expected.values()) == 63511837, "runtime manifest byte count differs")
    members = list(plain(resources.binroot).iterdir())
    actual = {p.name.lower(): p for p in members}
    require(len(members) == len(expected) and actual.keys() == expected.keys(), "runtime inventory changed")
    for name, (size, digest) in expected.items():
        _verify_file(actual[name], size, digest, check)
    for name in ("llama-server.exe", "llama-cli.exe"):
        _amd64(actual[name])
    _verify_file(resources.model, MODEL_BYTES, MODEL_SHA256, check)
    check()


def request(port: int, key: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    """One bounded non-generative request to the local server, no implicit retry."""
    require(type(port) is int and 0 < port <= 65535 and bool(key), "invalid local endpoint")
    require((path in ("/health", "/props") and body is None)
            or (path in ("/apply-template", "/tokenize") and isinstance(body, dict)),
            "endpoint forbidden in non-generation probe")
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET" if body is None else "POST", path,
                     body=None if body is None else json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8"),
                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read(2 * MIB + 1)
        require(len(raw) <= 2 * MIB, "unexpected API response size")
        return response.status, _object(raw)
    finally:
        conn.close()


def validate_props(props: dict[str, Any], model: Path) -> None:
    settings = props["default_generation_settings"]
    require(type(settings["n_ctx"]) is int and settings["n_ctx"] == 4096
            and type(props["total_slots"]) is int and props["total_slots"] == 1,
            "effective context or slot count differs")
    require(props["build_info"] == "b12024-ddf48f85c" and props["model_ftype"] == "Q8_0",
            "runtime build or quantization differs")
    require(isinstance(props["model_path"], str)
            and ntpath.isabs(props["model_path"])
            and ntpath.normcase(ntpath.normpath(props["model_path"])) == ntpath.normcase(ntpath.normpath(str(model))),
            "model path differs")
    template = props["chat_template"]
    require(isinstance(template, str) and hashlib.sha256(template.encode("utf-8")).hexdigest() == TEMPLATE_SHA256,
            "native template differs")
    require(settings["params"]["speculative.types"] == "none", "speculation enabled")
    modalities = props["modalities"]
    require(isinstance(modalities, dict) and set(modalities) == {"vision", "video", "audio"}
            and all(v is False for v in modalities.values()), "unexpected modalities")
    require(props["eos_token"] == "<|endoftext|>", "metadata EOS differs")


def inspect_objective(model: Path, message: str, prompt: bytes, ids: list[int],
                      get: Callable[[str, dict[str, Any] | None], dict[str, Any]]) -> dict[str, Any]:
    """Observe the live request and verify exact equality with admitted measurement."""
    props = get("/props", None)
    validate_props(props, model)
    stops = []
    for marker, idx in (("<|im_end|>", 248046), ("<|endoftext|>", 248044)):
        body = {"content": marker, "add_special": False, "parse_special": True}
        result = get("/tokenize", body)
        require(result == {"tokens": [idx]} and type(result["tokens"][0]) is int, "stop identity differs")
        stops.append({"request": body, "response": result})
    template_request = {"messages": [{"role": "user", "content": message}]}
    rendered = get("/apply-template", template_request)["prompt"]
    require(isinstance(rendered, str) and rendered.encode("utf-8") == prompt, "live prompt differs")
    token_request = {"content": rendered, "add_special": True, "parse_special": True}
    result = get("/tokenize", token_request)
    live = result["tokens"]
    require(isinstance(live, list) and all(type(x) is int for x in live)
            and live == ids, "live tokenization differs")
    return {"props": props, "stops": stops, "template_request": template_request,
            "tokenize_request": token_request, "tokens": live}
