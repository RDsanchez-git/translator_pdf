"""Bounded, pinned transfer of already admitted observations to a local worker.

Not a new extraction admission, durable authority, or document representation.
Only the observed preparation path is supported, never historical manual replay.
"""
import base64
from dataclasses import asdict, fields
import hashlib
import json
import math
from typing import Any, cast

from core.chunking.document_preparation import PreparedDocument, prepare_observed_document
from core.chunking.protected_unit import require
from core.extraction.document_evidence import (
    BlockRole, Box, DerivedAsset, EvidenceBlob, ExtractionEvidence, ObservedBlock,
    ObservedPage, ObservedSpan,
)

MAX_SNAPSHOT_BYTES = 128 * 1024 * 1024
CONTRACT = "r5.t2.observed-transfer.v1"


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _blob(value: EvidenceBlob) -> dict[str, str]:
    require(_sha(value.data) == value.sha256, "snapshot blob digest differs")
    return {"sha256": value.sha256, "data": base64.b64encode(value.data).decode("ascii")}


def _row(value: Any, names: set[str]) -> dict[str, Any]:
    require(isinstance(value, dict) and set(value) == names, "snapshot schema differs")
    return cast(dict[str, Any], value)


def _array(value: Any) -> list[Any]:
    require(isinstance(value, list), "snapshot array required")
    return cast(list[Any], value)


def _text(value: Any) -> str:
    require(isinstance(value, str), "snapshot text required")
    return cast(str, value)


def _optional_text(value: Any) -> str | None:
    return None if value is None else _text(value)


def _integer(value: Any) -> int:
    require(type(value) is int, "snapshot integer required")
    return cast(int, value)


def _optional_int(value: Any) -> int | None:
    return None if value is None else _integer(value)


def _number(value: Any) -> float:
    require(type(value) in (int, float) and math.isfinite(value), "snapshot finite number required")
    return cast(float, value)


def _box(value: Any) -> Box | None:
    if value is None:
        return None
    numbers = _array(value)
    require(len(numbers) == 4, "snapshot box shape")
    return (_number(numbers[0]), _number(numbers[1]), _number(numbers[2]), _number(numbers[3]))


def _read_blob(value: Any) -> EvidenceBlob:
    row = _row(value, {"data", "sha256"})
    encoded = _text(row["data"])
    require(len(encoded) <= MAX_SNAPSHOT_BYTES, "snapshot blob size")
    raw = base64.b64decode(encoded, validate=True)
    pin = _text(row["sha256"])
    require(_sha(raw) == pin, "snapshot blob digest differs")
    return EvidenceBlob(pin, raw)


def _span(value: Any) -> ObservedSpan:
    row = _row(value, {f.name for f in fields(ObservedSpan)})
    kind = row["kind"]
    if kind not in ("text", "math", "code"):
        raise ValueError("snapshot span kind differs")
    return ObservedSpan(_text(row["locator"]), kind, _text(row["text"]),
                        tuple(_text(v) for v in _array(row["styles"])),
                        _optional_text(row["link_target"]), _box(row["bbox"]))


def _block(value: Any) -> ObservedBlock:
    row = _row(value, {f.name for f in fields(ObservedBlock)})
    role = _text(row["role"])
    require(role in ("text", "document_title", "heading", "reference", "header", "footer",
                     "page_number", "aside", "footnote", "caption", "figure", "chart",
                     "table", "visual_body", "equation", "code"), "snapshot block role differs")
    continuation = row["reported_continuation"]
    require(continuation is None or type(continuation) is bool, "snapshot continuation type")
    return ObservedBlock(_text(row["locator"]), _optional_text(row["parent"]),
                         _integer(row["page_number"]), _optional_int(row["native_index"]),
                         _text(row["native_kind"]), cast(BlockRole, role), _box(row["bbox"]),
                         _optional_int(row["reported_level"]), continuation,
                         tuple(_span(v) for v in _array(row["spans"])),
                         _optional_text(row["literal"]), _optional_text(row["asset_path"]),
                         _optional_text(row["reported_anchor"]))


def _page(value: Any) -> ObservedPage:
    row = _row(value, {"number", "width_pt", "height_pt"})
    return ObservedPage(_integer(row["number"]), _number(row["width_pt"]), _number(row["height_pt"]))


def _asset(value: Any) -> DerivedAsset:
    row = _row(value, {"path", "evidence"})
    return DerivedAsset(_text(row["path"]), _read_blob(row["evidence"]))


def encode_document(document: PreparedDocument) -> tuple[bytes, str]:
    """Transfer only the complete current observed preparation."""
    document.require_complete_units()
    e = document.evidence
    require(document == prepare_observed_document(e, scientific_problems=document.scientific_problems),
            "snapshot requires observed preparation")
    blobs = (e.source, e.receipt, e.native, e.materialized, *(a.evidence for a in e.assets))
    require(sum(4 * ((len(b.data) + 2) // 3) for b in blobs) <= MAX_SNAPSHOT_BYTES,
            "snapshot size bound")
    raw = _json({"contract": CONTRACT, "plan": document.reference_sha256,
                 "scientific_problems": document.scientific_problems,
                 "evidence": {"profile": e.profile, "source": _blob(e.source),
                              **({"pdf_boundaries": e.pdf_boundaries} if e.pdf_boundaries else {}),
                              **({"editorial": e.editorial} if e.editorial is not None else {}),
                              "receipt": _blob(e.receipt), "native": _blob(e.native),
                              "materialized": _blob(e.materialized),
                              "pages": [asdict(p) for p in e.pages],
                              "blocks": [asdict(b) for b in e.blocks],
                              "assets": [{"path": a.path, "evidence": _blob(a.evidence)} for a in e.assets]}})
    require(len(raw) <= MAX_SNAPSHOT_BYTES, "snapshot size bound")
    return raw, _sha(raw)


def decode_document(raw: bytes, pin: str) -> PreparedDocument:
    """Reconstruct the same plan; the trusted parent's pin is a precondition."""
    require(0 < len(raw) <= MAX_SNAPSHOT_BYTES, "snapshot size bound")
    require(_sha(raw) == pin, "snapshot pin differs")

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        row: dict[str, Any] = {}
        for key, value in items:
            require(key not in row, "duplicate snapshot key")
            row[key] = value
        return row

    def bad_constant(value: str) -> None:
        raise ValueError("invalid snapshot constant: " + value)

    row = _row(json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant),
               {"contract", "plan", "scientific_problems", "evidence"})
    require(row["contract"] == CONTRACT, "snapshot contract differs")
    names = {f.name for f in fields(ExtractionEvidence)}
    if isinstance(row["evidence"], dict) and "pdf_boundaries" not in row["evidence"]:
        names.remove("pdf_boundaries")
    if isinstance(row["evidence"], dict) and "editorial" not in row["evidence"]:
        names.remove("editorial")
    e = _row(row["evidence"], names)
    evidence = ExtractionEvidence(_text(e["profile"]), _read_blob(e["source"]), _read_blob(e["receipt"]),
                                  _read_blob(e["native"]), _read_blob(e["materialized"]),
                                  tuple(_page(p) for p in _array(e["pages"])),
                                  tuple(_block(b) for b in _array(e["blocks"])),
                                  tuple(_asset(a) for a in _array(e["assets"])),
                                  tuple(_text(p) for p in _array(e.get("pdf_boundaries", []))),
                                  None if "editorial" not in e else tuple(
                                      (_text(loc), _text(kind), _integer(offset), _text(value))
                                      for loc, kind, offset, value in map(_array, _array(e["editorial"]))))
    document = prepare_observed_document(
        evidence, scientific_problems=tuple(_text(p) for p in _array(row["scientific_problems"])))
    require(document.reference_sha256 == row["plan"], "snapshot plan differs")
    require(encode_document(document)[0] == raw, "snapshot canonical bytes differ")
    return document
