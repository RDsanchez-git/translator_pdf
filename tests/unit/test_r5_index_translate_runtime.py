"""Synthetic runtime files and loopback API; no native execution."""
import hashlib
import json
from pathlib import Path
import struct

import pytest

from infra.adapters import index_translate_runtime as rt

pytestmark = pytest.mark.unit


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pe():
    raw = bytearray(128)
    raw[:2] = b"MZ"
    struct.pack_into("<I", raw, 0x3c, 64)
    raw[64:70] = b"PE\0\0\x64\x86"
    raw[88:90] = b"\x0b\x02"
    return bytes(raw)


@pytest.fixture
def resources(tmp_path, monkeypatch):
    root = tmp_path / "bin"
    root.mkdir()
    model = tmp_path / "model.gguf"
    model.write_bytes(b"synthetic weights")
    manifest = tmp_path / "runtime.json"
    records = []
    for name in ("llama-server.exe", "llama-cli.exe", *(f"file{i}.dll" for i in range(50))):
        raw = pe() if name.endswith(".exe") else b"x"
        (root / name).write_bytes(raw)
        records.append({"name": name, "bytes": len(raw), "sha256": digest(raw)})
    # Keep the exact production total without materializing 63 MB of fixtures.
    extra = 63511837 - sum(row["bytes"] for row in records)
    with (root / "file49.dll").open("ab") as stream:
        stream.truncate(extra + 1)
    records[-1]["bytes"] = extra + 1
    with (root / "file49.dll").open("rb") as stream:
        records[-1]["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    raw = json.dumps({"status": "RUNTIME_IDENTITY_INPUTS_OK", "errors": [],
                      "extracted_verified": records}).encode()
    manifest.write_bytes(raw)
    monkeypatch.setattr(rt, "RUNTIME_MANIFEST_SHA256", digest(raw))
    monkeypatch.setattr(rt, "MODEL_BYTES", model.stat().st_size)
    monkeypatch.setattr(rt, "MODEL_SHA256", digest(model.read_bytes()))
    return rt.IndexTranslateResources(root, model, manifest)


def test_verify_exact_runtime_inventory(resources):
    calls = []
    rt.verify_resources(resources, lambda: calls.append(1))
    assert len(calls) > 100


@pytest.mark.parametrize("change,reason", [
    ("manifest", "manifest pin"), ("extra", "inventory"), ("missing", "inventory"),
    ("runtime", "digest mismatch"), ("model", "digest mismatch"),
])
def test_resource_change_rejected(resources, change, reason):
    if change == "manifest":
        with resources.runtime_manifest.open("ab") as f:
            f.write(b" ")
    elif change == "extra":
        (resources.binroot / "extra.dll").touch()
    elif change == "missing":
        (resources.binroot / "file0.dll").unlink()
    elif change == "runtime":
        (resources.binroot / "file0.dll").write_bytes(b"y")
    else:
        resources.model.write_bytes(b"X" * resources.model.stat().st_size)
    with pytest.raises(RuntimeError, match=reason):
        rt.verify_resources(resources, lambda: None)


@pytest.mark.parametrize("change", ["signature", "machine", "magic", "offset"])
def test_pe_rejects_incompatible_runtime(tmp_path, change):
    raw = bytearray(pe())
    offset = {"signature": 64, "machine": 68, "magic": 88, "offset": 60}[change]
    raw[offset] ^= 0xff
    path = tmp_path / "bad.exe"
    path.write_bytes(raw)
    with pytest.raises(RuntimeError):
        rt._amd64(path)


def test_relative_resource_paths_rejected(tmp_path):
    with pytest.raises(RuntimeError, match="absolute"):
        rt.IndexTranslateResources(Path("bin"), tmp_path / "model", tmp_path / "manifest")


@pytest.mark.parametrize("path,body", [("/completion", {}), ("/props", {}), ("/tokenize", None)])
def test_generation_or_wrong_method_not_allowed(path, body, monkeypatch):
    monkeypatch.setattr(rt.http.client, "HTTPConnection", lambda *a, **k: pytest.fail("must not connect"))
    with pytest.raises(RuntimeError, match="endpoint forbidden"):
        rt.request(12345, "synthetic", path, body)
