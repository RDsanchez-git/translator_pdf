"""Native MinerU capture in an already admitted, supervised provider process.

No model imports, environment provisioning or publication here. The caller owns
the effective config, resource admission, process lifetime and durable receipt.
"""
import hashlib
import json
from pathlib import Path
from typing import Protocol
import re


class CaptureError(ValueError):
    """The capture cannot be admitted as complete."""


class Writer(Protocol):
    def write(self, path: str, data: bytes) -> None: ...
    def write_string(self, path: str, data: str) -> None: ...


class NativeResult(Protocol):
    def to_json(self) -> str: ...
    def save(self, writer: Writer) -> None: ...


class NativeParser(Protocol):
    def parse(self, path: Path, *, page_range: str = "") -> NativeResult: ...
    def close(self) -> None: ...


class NativeReader(Protocol):
    def __call__(self, payload: str) -> NativeResult: ...


class ExclusiveWriter:
    """Accept only the fixed public save() output family in a fresh directory."""

    def __init__(self, root: Path):
        root.mkdir(exist_ok=False)
        self.root = root

    def write(self, path: str, data: bytes) -> None:
        if path not in {"markdown.md", "middle_json.json", "structured_content.json"}:
            if not re.fullmatch(r"images/[A-Za-z0-9_-]+\.[A-Za-z0-9]+", path):
                raise CaptureError("unsupported native output path")
        target = self.root / path
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)

    def write_string(self, path: str, data: str) -> None:
        self.write(path, data.encode("utf-8"))


def _check_pages(payload: str, expected_pages: int) -> None:
    doc = json.loads(payload)
    if (doc.get("schema") != "docvortex.middle" or doc.get("schema_version") != "2.0"
            or doc.get("is_full_document") is not True):
        raise CaptureError("unsupported native document")
    pages = doc.get("pages")
    if (not isinstance(pages, list) or len(pages) != expected_pages
            or [page["page_idx"] for page in pages] != list(range(expected_pages))):
        raise CaptureError("native page coverage/order mismatch")


def capture_native(*, parser: NativeParser, reader: NativeReader, source: bytes,
                   expected_sha256: str, expected_pages: int, output: Path) -> None:
    """Capture once, use the native reader to check the materialized roundtrip.

    An existing parser is owned by this call, including on rejection.
    A fresh capture directory, not an accepted result or generation authority,
    is the only output. Failure leaves evidence; never retry here.
    """
    try:
        if hashlib.sha256(source).hexdigest() != expected_sha256 or expected_pages < 1:
            raise CaptureError("source identity or expected cardinality mismatch")
        output.mkdir(exist_ok=False)
        snapshot = output / "source.pdf"
        with snapshot.open("xb") as stream:
            stream.write(source)
        result = parser.parse(snapshot, page_range="")
        native = result.to_json()
        with (output / "native_middle.json").open("x", encoding="utf-8", newline="") as stream:
            stream.write(native)
        _check_pages(native, expected_pages)
        result.save(ExclusiveWriter(output / "official"))
        official = output / "official"
        exported = (official / "middle_json.json").read_text(encoding="utf-8")
        _check_pages(exported, expected_pages)
        restored = reader(exported)
        if json.loads(restored.to_json()) != json.loads(exported):
            raise CaptureError("native materialized roundtrip changed representation")
        if snapshot.read_bytes() != source:
            raise CaptureError("source snapshot changed")
        for name in ("markdown.md", "structured_content.json"):
            if not (official / name).is_file():
                raise CaptureError("incomplete official export")
    finally:
        parser.close()
