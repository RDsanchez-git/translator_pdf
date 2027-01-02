"""Adapt the fixed MinerU Basic/txt evidence contract without invoking the SDK."""
from contextlib import closing
import hashlib
import io
import json
import math
import re
import struct
import unicodedata
import zlib
from dataclasses import replace
from collections.abc import Iterator, Mapping
from itertools import groupby
from typing import TYPE_CHECKING

from core.extraction.coverage import PageGeometry, PhysicalCharacter
if TYPE_CHECKING:
    import pypdfium2 as pdfium

from infra.adapters import mineru_host as host
from core.chunking.document_preparation import (
    RUN_IN, accent_groups, boundary_pin, column_breaks, display_candidate, page_boundaries,
    raised_word, run_in_candidates, section_gap,
)
from core.extraction.document_evidence import (
    BlockRole, Box, DerivedAsset, EvidenceBlob, ExtractionEvidence,
    ObservedBlock, ObservedPage, ObservedSpan, image_suffix,
)

PROFILE = "mineru-basic-medium-txt"
_ROLES: Mapping[str, BlockRole] = {
    "text": "text", "doc_title": "document_title", "paragraph_title": "heading",
    "ref_text": "reference", "header": "header", "footer": "footer",
    "page_number": "page_number", "aside_text": "aside", "page_footnote": "footnote",
    "image": "figure", "chart": "chart", "table": "table",
    "image_caption": "caption", "chart_caption": "caption", "table_caption": "caption",
    "image_footnote": "footnote", "chart_footnote": "footnote", "table_footnote": "footnote",
    "image_body": "visual_body", "chart_body": "visual_body", "table_body": "visual_body",
    "equation": "equation", "code": "code",
    "code_caption": "caption", "code_footnote": "footnote",
    "code_body": "visual_body", "algorithm_body": "visual_body",
}
_CODE_BODIES = {"code": "code_body", "algorithm": "algorithm_body"}
_GROUPS = {
    "image": ("image_body", "image_caption", "image_footnote"),
    "chart": ("chart_body", "chart_caption", "chart_footnote"),
    "table": ("table_body", "table_caption", "table_footnote"),
    "code": (*_CODE_BODIES.values(), "code_caption", "code_footnote"),
}
_COLLECTIONS = {
    "list": ("text", "ref_text", "list"),
    "index": ("text", "doc_title", "paragraph_title", "index"),
}
_ASSET_KINDS = frozenset(("image_body", "chart_body", "table_body", "equation"))
_STYLES = frozenset(("bold", "italic", "underline", "emphasis", "strikethrough",
                     "superscript", "subscript"))
_EFFECTIVE = {
    "tier": "basic", "effort": "medium", "parse_mode": "txt",
    "image_analysis": True, "model_source": "local", "small_backend": "onnx",
    "onnx_device": "cpu", "llm_aided_title_leveling": False,
    "llm_aided_table_merge": False,
}


class EvidenceError(ValueError):
    """Unadmitted or inconsistent evidence, never an automatic fallback."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise EvidenceError(f"[R5-EXTRACT-001] {reason}")


def _object(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict) or not all(isinstance(k, str) for k in value):
        raise EvidenceError(f"[R5-EXTRACT-001] expected object at {where}")
    return {k: v for k, v in value.items()}


def _array(value: object, where: str) -> list[object]:
    if not isinstance(value, list):
        raise EvidenceError(f"[R5-EXTRACT-001] expected array at {where}")
    return list(value)


def _string(value: object, where: str) -> str:
    if not isinstance(value, str):
        raise EvidenceError(f"[R5-EXTRACT-001] expected string at {where}")
    return value


def _integer(value: object, where: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise EvidenceError(f"[R5-EXTRACT-001] expected integer at {where}")
    return value


def _number(value: object, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvidenceError(f"[R5-EXTRACT-001] expected number at {where}")
    try:
        result = float(value)
    except OverflowError as exc:
        raise EvidenceError(f"[R5-EXTRACT-001] number overflow at {where}") from exc
    _require(math.isfinite(result), f"nonfinite number at {where}")
    return result


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        _require(key not in result, f"duplicate JSON key {key}")
        result[key] = value
    return result


def _bad_constant(value: str) -> object:
    raise EvidenceError(f"[R5-EXTRACT-001] invalid JSON constant {value}")


def _json(data: bytes) -> dict[str, object]:
    try:
        value: object = json.loads(data.decode("utf-8"), object_pairs_hook=_pairs,
                                   parse_constant=_bad_constant)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("[R5-EXTRACT-001] invalid UTF-8 JSON") from exc
    return _object(value, "/")


def _blob(data: bytes) -> EvidenceBlob:
    _require(isinstance(data, bytes), "evidence must be immutable bytes")
    return EvidenceBlob(hashlib.sha256(data).hexdigest(), data)


def _artifact(records: Mapping[str, dict[str, object]], path: str, data: bytes) -> EvidenceBlob:
    blob = _blob(data)
    row = records.get(path)
    _require(row is not None, f"undeclared artifact {path}")
    if row is None:
        raise EvidenceError(f"[R5-EXTRACT-001] missing artifact {path}")
    _require(row.get("sha256") == blob.sha256 and
             _integer(row.get("bytes"), path) == len(data), f"artifact identity mismatch {path}")
    return blob


def _physical_pages(data: bytes) -> tuple[ObservedPage, ...]:
    try:
        import pypdfium2 as pdfium
        from pypdfium2 import raw as pdfium_raw

        with pdfium.PdfDocument(data) as doc:
            _require(pdfium_raw.FPDF_GetSecurityHandlerRevision(doc.raw) == -1 and len(doc) > 0,
                     "PDF must be readable and unencrypted")
            pages = []
            for i in range(len(doc)):
                page = doc[i]
                try:
                    _require(page.get_rotation() == 0, "rotated pages outside first increment")
                    width, height = page.get_size()
                    _require(math.isfinite(width) and math.isfinite(height) and
                             width > 0 and height > 0, "invalid physical dimensions")
                    pages.append(ObservedPage(i + 1, width, height))
                finally:
                    page.close()
            return tuple(pages)
    except EvidenceError:
        raise
    except Exception as exc:
        raise EvidenceError("[R5-EXTRACT-001] cannot inspect source PDF") from exc


def _compare(native: object, official: object, where: str, refs: dict[str, str]) -> None:
    """Only materialization of an asset path may differ from native evidence."""
    _require(type(native) is type(official), f"materialization type mismatch {where}")
    if isinstance(native, dict):
        n, x = _object(native, where), _object(official, where)
        added = x.keys() - n.keys()
        if added:
            _require(added == {"image_path"} and where.startswith("/pages/") and
                     isinstance(n.get("type"), str) and n.get("type") in _ASSET_KINDS,
                     f"unexpected materialization fields {where}")
        _require(n.keys() <= x.keys(), f"materialization removed fields {where}")
        if "image_path" in x and where.startswith("/pages/"):
            _require(isinstance(n.get("type"), str) and n.get("type") in _ASSET_KINDS,
                     f"asset path on unsupported element {where}")
            path = _string(x["image_path"], where)
            _require(re.fullmatch(r"images/[A-Za-z0-9_.-]+", path) is not None and
                     path.split("/")[-1] not in {".", ".."}, f"unsafe asset path {where}")
            refs[where] = path
        for key, value in n.items():
            _compare(value, x[key], f"{where}/{key}", refs)
    elif isinstance(native, list):
        right = _array(official, where)
        _require(len(native) == len(right), f"materialization length mismatch {where}")
        for i, (left, value) in enumerate(zip(native, right)):
            _compare(left, value, f"{where}/{i}", refs)
    else:
        _require(native == official, f"materialization changed native value {where}")


def _bbox(value: object, where: str) -> Box | None:
    if value is None:
        return None
    items = _array(value, where)
    _require(len(items) == 4, f"invalid bbox length {where}")
    x0, y0, x1, y1 = (_number(item, where) for item in items)
    _require(0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1, f"invalid bbox {where}")
    return (x0, y0, x1, y1)


def _spans(value: object, where: str, link: str | None = None) -> tuple[ObservedSpan, ...]:
    result: list[ObservedSpan] = []
    for i, item in enumerate(_array(value, where)):
        loc = f"{where}/{i}"
        row = _object(item, loc)
        kind = row.get("type")
        if kind == "hyperlink":
            _require(link is None and row.keys() == {"type", "url", "content"},
                     f"unsupported hyperlink {loc}")
            target = _string(row["url"], loc)
            _require(bool(target), f"empty hyperlink {loc}")
            children = _spans(row["content"], f"{loc}/content", target)
            _require(bool(children), f"empty hyperlink content {loc}")
            result.extend(children)
            continue
        _require(kind in ("text", "equation_inline", "code_inline"), f"unsupported span {loc}")
        allowed = {"type", "content", "styles"} if kind == "text" else {"type", "content"}
        _require(row.keys() <= allowed, f"unsupported span field {loc}")
        text = _string(row.get("content"), loc)
        _require(bool(text) and (kind != "equation_inline" or bool(text.strip())),
                 f"empty span {loc}")
        styles = tuple(_string(s, loc) for s in _array(row.get("styles", []), loc))
        _require(all(s in _STYLES for s in styles) and
                 not {"subscript", "superscript"} <= set(styles), f"invalid styles {loc}")
        span_kind = "math" if kind == "equation_inline" else "code" if kind == "code_inline" else "text"
        result.append(ObservedSpan(loc, span_kind, text, styles, link))
    return tuple(result)


def _blocks(value: object, where: str, page: int, refs: Mapping[str, str],
            parent: str | None = None, *, container: str | None = None,
            bibliography: bool = False) -> list[ObservedBlock]:
    result: list[ObservedBlock] = []
    previous = -1
    for i, item in enumerate(_array(value, where)):
        loc = f"{where}/{i}"
        row = _object(item, loc)
        kind = _string(row.get("type"), loc)
        # DocVortex infers the list subtype by majority. Some entries remain text.
        role = "reference" if bibliography and kind == "text" else _ROLES.get(kind)
        if container in _COLLECTIONS:
            _require(kind in _COLLECTIONS[container], f"unsupported collection child {loc}")
        elif container is not None:
            error = "unsupported code body" if container == "code" else "unsupported visual group"
            _require(kind in _GROUPS[container], f"{error} {parent}")
        elif role in ("caption", "visual_body") or (role == "footnote" and kind != "page_footnote"):
            raise EvidenceError(f"[R5-EXTRACT-001] orphan visual child {loc}")
        if role is None and kind not in _COLLECTIONS:
            raise EvidenceError(f"[R5-EXTRACT-001] unsupported block type {kind} at {loc}")
        allowed = {"type", "index", "bbox", "content"}
        if kind == "code":
            allowed.update(("sub_type", "guess_lang"))
        if kind in ("image", "chart", "list"):
            allowed.add("sub_type")
            subtype = row.get("sub_type")
            _require(subtype is None or isinstance(subtype, str) and bool(subtype.strip())
                     and (kind != "list" or subtype in ("text", "ref_text")),
                     f"invalid subtype {loc}")
        if kind == "table":
            allowed.add("cell_merge")
            merge = row.get("cell_merge")
            _require(merge is None or isinstance(merge, list) and
                     all(type(flag) is int and flag in (0, 1) for flag in merge),
                     f"invalid table merge {loc}")
        if kind in ("text", "ref_text", "list", "table"):
            allowed.add("continues_prev")
        if kind in ("text", "doc_title", "paragraph_title") or role in ("caption", "footnote"):
            allowed.add("anchor")
        if kind in ("doc_title", "paragraph_title"):
            allowed.add("level")
        if kind in _ASSET_KINDS:
            allowed.add("image_path")
        _require(row.keys() <= allowed, f"unsupported block field {loc}")
        index = None if row.get("index") is None else _integer(row["index"], loc)
        _require(index is None or index >= 0, f"invalid index {loc}")
        box = _bbox(row.get("bbox"), loc)
        if container is None:
            if index is None or index <= previous or box is None:
                raise EvidenceError(f"[R5-EXTRACT-001] invalid top-level order/region {loc}")
            previous = index
        level = None if row.get("level") is None else _integer(row["level"], loc)
        if kind == "doc_title":
            _require(level == 1, f"invalid document title level {loc}")
        if kind == "paragraph_title":
            _require(level is not None and 2 <= level <= 6, f"invalid heading level {loc}")
        anchor = None if row.get("anchor") is None else _string(row["anchor"], loc)
        continuation = row.get("continues_prev")
        _require(continuation is None or isinstance(continuation, bool), f"invalid continuation {loc}")
        _require(parent is None or "continues_prev" not in row, f"nested continuation {loc}")
        raw = row.get("content")
        if kind in _COLLECTIONS:
            # Keep leaf JSON pointers and native order. Never infer numbering or join lists.
            references = kind == "list" and (row.get("sub_type") == "ref_text" or
                                              (bibliography and row.get("sub_type") is None))
            _require((continuation is not True or references) and bool(_array(raw, loc)),
                     f"unsupported collection {loc}")
            result.extend(_blocks(raw, f"{loc}/content", page, refs, container=kind,
                                  bibliography=references))
            continue
        assert role is not None
        children: list[ObservedBlock] = []
        spans: tuple[ObservedSpan, ...] = ()
        literal = None
        if kind in _GROUPS:
            expected = _GROUPS[kind][0]
            if kind == "code":
                subtype = row.get("sub_type")
                if not isinstance(subtype, str):
                    raise EvidenceError(f"[R5-EXTRACT-001] unsupported code group {loc}")
                # Legacy plain listings may omit the language hint.
                _require(subtype in _CODE_BODIES and (
                    row.get("guess_lang") is None if subtype == "algorithm"
                    else isinstance(row.get("guess_lang", ""), str)), f"unsupported code group {loc}")
                expected = _CODE_BODIES[subtype]
            children = _blocks(raw, f"{loc}/content", page, refs, loc, container=kind)
            bodies = [c for c in children if c.role == "visual_body"]
            error = "unsupported code body" if kind == "code" else "unsupported visual group"
            _require(len(bodies) == 1 and bodies[0].native_kind == expected, f"{error} {loc}")
            _require(bodies[0].native_index == index and bodies[0].bbox == box,
                     f"unsupported code body {loc}" if kind == "code" else f"visual body differs from parent {loc}")
            if kind == "code" and len(children) == 1:
                children = []  # Keep the established single-crop identity for plain listings.
        elif kind in _CODE_BODIES.values():
            # Only validate the transcript. Neither model nor TeX consumes it.
            if kind == "code_body":
                _require(isinstance(raw, str), f"unsupported code body {parent}")
            else:
                transcript = _spans(raw, f"{loc}/content")
                _require(any(span.text.strip() for span in transcript), f"unsupported code body {parent}")
        elif kind in _ASSET_KINDS:
            literal = _string(raw, loc)
            _require(loc in refs, f"missing materialized asset {loc}")
        else:
            spans = _spans(raw, f"{loc}/content")
        result.append(ObservedBlock(loc, parent, page, index, kind, role, box, level,
                                    continuation if isinstance(continuation, bool) else None,
                                    spans, literal, refs.get(loc), anchor))
        result.extend(children)
    return result


_MAX_VISUAL_PIXELS = 12_000_000


def _rgb_has_variation(width: int, height: int, stride: int, pixels: bytes,
                       channels: int = 3) -> bool:
    """Inspect only visible RGB, BGR or grayscale pixels; row padding is never visual evidence."""
    active = width * channels
    _require(channels in (1, 3) and width > 0 and height > 0 and stride >= active
             and len(pixels) == stride * height, "invalid RGB bitmap layout")
    uniform_row = pixels[:channels] * width
    return any(pixels[offset:offset + active] != uniform_row
               for offset in range(0, len(pixels), stride))


def validate_mineru_visuals(evidence: ExtractionEvidence) -> None:
    """Inspect admitted JPEGs once per digest. Derived PNGs are checked at creation."""
    checked: set[str] = set()
    for asset in evidence.assets:
        blob = asset.evidence
        if blob.sha256 in checked or image_suffix(blob.data) != ".jpg":
            continue
        import pypdfium2 as pdfium

        try:
            with pdfium.PdfDocument.new() as doc, closing(pdfium.PdfImage.new(doc)) as image:
                image.load_jpeg(io.BytesIO(blob.data), inline=True)
                width, height = image.get_px_size()
                _require(0 < width * height <= _MAX_VISUAL_PIXELS, "invalid or oversized visual")
                bitmap = image.get_bitmap()
                try:
                    _require((bitmap.width, bitmap.height) == (width, height)
                             and bitmap.mode in ("L", "BGR", "RGB"), "invalid visual bitmap")
                    _require(_rgb_has_variation(width, height, bitmap.stride,
                                                bytes(bitmap.buffer), bitmap.n_channels),
                             "uniform visual asset")
                finally:
                    # No view escapes. PDFium owns the buffer until close.
                    bitmap.warn_on_close = False
                    bitmap.close()
        except pdfium.PdfiumError as exc:
            raise EvidenceError("[R5-EXTRACT-001] unreadable visual asset") from exc
        checked.add(blob.sha256)


def _rgb_png(width: int, height: int, stride: int, pixels: bytes) -> bytes:
    """Lossless RGB rows from PDFium, without a second imaging dependency."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = b"".join(b"\0" + pixels[i * stride:i * stride + width * 3] for i in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def _webp_png(data: bytes) -> bytes:
    """Called only in the provider worker. Bound the canvas before decoding."""
    from PIL import Image

    _require(data[:4] == b"RIFF" and data[8:16] == b"WEBPVP8L" and len(data) >= 25
             and int.from_bytes(data[4:8], "little") == len(data) - 8 and data[20] == 47,
             "expected a single lossless WebP")
    header = int.from_bytes(data[21:25], "little")
    width, height = (header & 16383) + 1, ((header >> 14) & 16383) + 1
    _require(width * height <= _MAX_VISUAL_PIXELS, "oversized WebP")
    with Image.open(io.BytesIO(data), formats=["WEBP"]) as image:
        _require(image.size == (width, height) and image.mode == "RGB" and getattr(image, "n_frames", 1) == 1,
                 "unsupported WebP canvas")
        pixels = image.tobytes()
    _require(_rgb_has_variation(width, height, width * 3, pixels), "uniform visual asset")
    return _rgb_png(width, height, width * 3, pixels)


def _crop(page: "pdfium.PdfPage", box: Box, error: str, *, clear_edges: bool = False) -> bytes:
    scale = 4
    x0, y0, x1, y1 = box
    w, h = page.get_size()
    _require(max(w, h) * scale <= 65536, error)
    # Normalized top-left coordinates to PDFium margins. Round outwards.
    crop = tuple(math.floor(v * scale) / scale for v in
                 (x0 * w, (1 - y1) * h, (1 - x1) * w, y0 * h))
    width = math.ceil(w * scale) - int((crop[0] + crop[2]) * scale)
    height = math.ceil(h * scale) - int((crop[1] + crop[3]) * scale)
    _require(min(width, height) > 1 and width * height <= _MAX_VISUAL_PIXELS, error)
    bitmap = page.render(scale=scale, crop=crop, rev_byteorder=True)
    try:
        _require(bitmap.mode == "RGB" and (bitmap.width, bitmap.height) == (width, height), error)
        pixels = bytes(bitmap.buffer)
        _require(_rgb_has_variation(width, height, bitmap.stride, pixels), error)
        if clear_edges:
            stride = bitmap.stride
            white = b"\xff"*(3*width)
            if (pixels[:3*width] != white or pixels[(height-1)*stride:(height-1)*stride+3*width] != white
                    or any(pixels[y*stride:y*stride+3] != b"\xff"*3
                           or pixels[y*stride+3*width-3:y*stride+3*width] != b"\xff"*3
                           for y in range(1, height-1))):
                return b""
        png = _rgb_png(width, height, bitmap.stride, pixels)
    finally:
        bitmap.close()
    return png


def _font(layer: "pdfium.PdfTextPage", index: int) -> tuple[bytes, bool] | None:
    import ctypes
    from pypdfium2 import raw
    flags = ctypes.c_int()
    buf = ctypes.create_string_buffer(512)
    n = raw.FPDFText_GetFontInfo(layer.raw, index, buf, len(buf), ctypes.byref(flags))
    if not 1 < n <= len(buf) or not buf.value:
        return None
    # Standard PDF faces need not embed a font descriptor with the italic flag.
    italic = buf.value in (b"Helvetica-Oblique", b"Helvetica-BoldOblique", b"Times-Italic",
                           b"Times-BoldItalic", b"Courier-Oblique", b"Courier-BoldOblique")
    return buf.value, italic or bool(flags.value & 64)


def _italic_runs(layer: "pdfium.PdfTextPage", text: str, chars: list[PhysicalCharacter]
                 ) -> Iterator[tuple[int, str]]:
    # Require exact, whole-span alignment and a change from a known upright face.
    positions = [i for i, c in enumerate(text) if not c.isspace()]
    if len(positions) != len(chars) or not positions or "".join(text[i] for i in positions) != "".join(chr(c.codepoint) for c in chars):
        return
    fonts = [_font(layer, c.index) for c in chars]
    if None in fonts or not any(f and not f[1] for f in fonts):
        return
    start = 0
    for italic, group in groupby(fonts, key=lambda f: bool(f and f[1])):
        end = start + sum(1 for _ in group)
        if italic:
            x, y = positions[start], positions[end-1] + 1
            value = text[x:y]
            if (sum(c.isalpha() for c in value) >= 2 and not (x and text[x-1].isalnum())
                    and not (y < len(text) and text[y].isalnum())):
                yield x, value
        start = end


def _complex_risk(tex: str) -> bool:
    return bool(re.search(r"\\(?:sum|prod|int|iint|oint|frac|dfrac|tfrac|sqrt|hat|tilde|bar|vec|overline|widehat|widetilde)\b", tex)
                or ("_" in tex and "^" in tex))


def _extra_delimiter(tex: str, native: str) -> bool:
    # Compare only literal delimiters, never the Unicode spelling of an operator.
    # Optional TeX arguments and paired interval notation are not evidence.
    if any(token in tex for token in (r"\sqrt", r"\begin{aligned}", r"\left", r"\right")):
        return False
    return any(tex.count(a) > tex.count(b) and tex.count(a) > native.count(a)
               and native.count(a) == native.count(b)
               for a, b in (("[", "]"), ("]", "["), ("(", ")"), (")", "(")))


def _bounded_run(geometry: PageGeometry, part: list[PhysicalCharacter]) -> list[PhysicalCharacter]:
    """Unmapped ink may be internal to the run, never extend its envelope."""
    boxes = [c.bbox for c in part if c.bbox]
    if not boxes or len(boxes) != len(part):
        return []
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    owned = {c.index for c in part}
    result = []
    for item in geometry.locations[part[0].index:part[-1].index+1]:
        c = item.character
        if item.disposition in ("generated", "space"):
            continue
        if c.index not in owned:
            b = c.bbox
            if (item.disposition != "unmapped" or not b or
                    not (left <= b[0] < b[2] <= right and top <= b[1] < b[3] <= bottom)):
                return []
        result.append(c)
    return result


def _isolated_math(page: "pdfium.PdfPage", geometry: PageGeometry, chars: list[PhysicalCharacter],
                   *, stacked: bool = False) -> tuple[int, DerivedAsset] | None:
    # Only a short single line with an exclusive physical rectangle can replace inline TeX.
    boxes = [c.bbox for c in chars if c.bbox is not None]
    if not boxes or len(boxes) != len(chars):
        return None
    w, h = page.get_size()
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    if ((right-left)*w > 120 or (bottom-top)*h > 24 or
            any(b[0] < a[0] and (not stacked or b[2] <= a[0] or min(a[3], b[3]) > max(a[1], b[1]))
                for a, b in zip(boxes, boxes[1:]))):
        return None
    # Tight upper edge for stacked runs in dense leading. _crop rounds outward.
    rect = left-.4/w, top if stacked else top-.4/h, right+.4/w, bottom+.4/h
    if min(rect) <= 0 or max(rect) >= 1:
        return None
    own = {c.index for c in chars}
    for item in geometry.locations:
        c = item.character
        if c.index in own or item.disposition in ("space", "generated", "unpainted", "outside"):
            continue
        if not c.bbox or (c.bbox[0] < rect[2]+.25/w and c.bbox[2] > rect[0]-.25/w
                          and c.bbox[1] < rect[3]+.25/h and c.bbox[3] > rect[1]-.25/h):
            return None
    # Only optional rasterization may abstain. A source/geometry custody
    # failure must continue to propagate from the independent inspection.
    from pypdfium2 import PdfiumError
    try:
        image = _crop(page, rect, "inline math crop")
    except EvidenceError as exc:
        if str(exc) != "[R5-EXTRACT-001] inline math crop":
            raise
        return None
    except PdfiumError:
        return None
    blob = _blob(image)
    return round(1000*w*(rect[2]-rect[0])), DerivedAsset("rendered/"+blob.sha256+".png", blob)


def _interleaved(text: ObservedBlock, equation: ObservedBlock, streams: dict[str, list[PhysicalCharacter]],
                 images: dict[str, bytes]) -> int | None:
    """Return a cut in millionths only inside a confirmed blank band of our own RGB derivative."""
    a, b = text.bbox, equation.bbox
    if not a or not b or not (b[1] < a[1] < a[3] < b[3] and a[2] <= b[0]):
        return None
    if (text.reported_continuation or text.parent or equation.parent or
            any(s.kind != "text" for s in text.spans) or not equation.asset_path):
        return None
    glyphs = streams.get(text.locator, [])
    if not glyphs or "".join(chr(c.codepoint) for c in glyphs) != "".join(
            "".join(s.text for s in text.spans).split()):
        return None
    boxes = [c.bbox for c in streams.get(equation.locator, []) if c.bbox]
    if (not any(box[3] < a[1] for box in boxes) or not any(box[1] > a[3] for box in boxes)
            or any(box[1] < a[3] and box[3] > a[1] for box in boxes)):
        return None
    png = images.get(equation.asset_path, b"")
    if len(png) < 57 or png[37:41] != b"IDAT" or png[24:29] != b"\x08\x02\0\0\0":
        return None
    w, h = struct.unpack(">II", png[16:24])
    if not w or not h or w*h > _MAX_VISUAL_PIXELS or int.from_bytes(png[33:37], "big") != len(png)-57:
        return None
    cut = round(1000000 * ((a[1]+a[3])/2-b[1]) / (b[3]-b[1]))
    line = round(cut*h/1000000)
    if not 2 <= line <= h-2:
        return None
    stride = 1+3*w
    try:
        rows = zlib.decompressobj().decompress(png[41:-16], (line+2)*stride)
    except zlib.error:
        return None
    if rows[(line-2)*stride:] != (b"\0"+b"\xff"*(3*w))*4:
        return None
    return cut


def _run_in_faces(layer: "pdfium.PdfTextPage", block: ObservedBlock,
                  chars: list[PhysicalCharacter]) -> tuple[bytes, bytes] | None:
    """Match the opening exactly, including a possible acronym in the heading face."""
    match = RUN_IN.match(block.spans[0].text, 0, 128)
    if not match:
        return None
    prefix = "".join(match[0].split())
    if prefix != "".join(chr(c.codepoint) for c in chars[:len(prefix)]):
        return None
    faces = [_font(layer, c.index) for c in chars[:len(prefix)]]
    first, last = faces[0], faces[-1]
    if not first or not last or first[0] == last[0] or last[1]:
        return None
    split = len("".join(match[1].split()))
    word = len(match[0].split()[-1])
    if (faces[:split] != [first] * split or faces[-word:] != [last] * word
            or [face for face, _ in groupby(faces)] != [first, last]):
        return None
    return first[0], last[0]


def _formula_region(page: "pdfium.PdfPage", geometry: PageGeometry,
                    chars: list[PhysicalCharacter], block_box: Box | None) -> tuple[int, DerivedAsset] | None:
    """Bound a display by its native box, an inline run by its two physical boundaries."""
    if not chars or any(not c.bbox for c in chars):
        return None
    w, h = page.get_size()
    owned = {c.index for c in chars}
    boxes = [c.bbox for c in chars if c.bbox]
    if block_box:
        boxes.append(block_box)
    for item in geometry.locations:
        if item.disposition != "unmapped":
            continue
        c = item.character
        box = c.bbox
        if box and ((block_box and block_box[0] <= box[0] and box[2] <= block_box[2]
                     and block_box[1] <= box[1] and box[3] <= block_box[3])
                    or (not block_box and chars[0].index < c.index < chars[-1].index
                        and min(b[0] for b in boxes) <= box[0] and box[2] <= max(b[2] for b in boxes))):
            boxes.append(box)
            owned.add(c.index)
    l, t = min(b[0] for b in boxes), min(b[1] for b in boxes)
    r, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    if block_box and (l < block_box[0]-1/w or r > block_box[2]+1/w
                      or t < block_box[1]-1/h or bottom > block_box[3]+1/h):
        return None
    from pypdfium2 import PdfiumError
    for padding, below in ((1., 1.), (1., 1.5), (1.5, 1.), (1.5, 1.5), (.5, .5), (.25, .25)):
        side = min(1.0, padding)
        rect = l-side/w, t-padding/h, r+side/w, bottom+below/h
        width = (rect[2]-rect[0])*w
        if (min(rect) <= 0 or max(rect) >= 1 or width > (240 if block_box else 121)
                or (rect[3]-rect[1])*h > 24):
            continue
        if any(not (b := v.character.bbox) or (b[0] < rect[2]+.25/w and b[2] > rect[0]-.25/w
               and b[1] < rect[3]+.25/h and b[3] > rect[1]-.25/h)
               for v in geometry.locations if v.character.index not in owned
               and v.disposition not in ("space", "generated", "unpainted", "outside")):
            continue
        try:
            data = _crop(page, rect, "formula crop", clear_edges=True)
        except EvidenceError as exc:
            if str(exc) != "[R5-EXTRACT-001] formula crop":
                raise
            return None
        except PdfiumError:
            return None
        if data:
            blob = _blob(data)
            return round(1000*width), DerivedAsset("rendered/"+blob.sha256+".png", blob)
    return None


def _physical_run(physical: str, prefix: str, suffix: str) -> tuple[int, int] | None:
    prefix = "".join(prefix.split())[-24:]
    suffix = "".join(suffix.split())[:24]
    if len(prefix) < 4 or physical.count(prefix) != 1:
        return None
    start = physical.index(prefix)+len(prefix)
    if not suffix:
        return start, len(physical)
    if physical.count(suffix, start) != 1:
        return None
    return start, physical.index(suffix, start)


def _editorial(evidence: ExtractionEvidence) -> ExtractionEvidence:
    from infra.adapters.pdfium_coverage import inspect_geometry

    facts: list[tuple[str, str, int, str]] = []
    images = {a.path: a.evidence.data for a in evidence.assets if a.path.startswith("rendered/")}
    extras: dict[str, DerivedAsset] = {}
    total = 0

    def observe(page: "pdfium.PdfPage", layer: "pdfium.PdfTextPage", geometry: PageGeometry,
                blocks: tuple[ObservedBlock, ...]) -> None:
        nonlocal total
        streams: dict[str, list[PhysicalCharacter]] = {}
        for item in geometry.locations:
            if item.disposition == "candidate":
                streams.setdefault(item.locators[0], []).append(item.character)
        for caption, a, b in run_in_candidates(blocks):
            faces = _run_in_faces(layer, caption, streams.get(caption.locator, []))
            if faces and all(_run_in_faces(layer, p, streams.get(p.locator, [])) == faces for p in (a, b)):
                facts.append((caption.locator, "run_in", 0, a.locator + " " + b.locator))
        for text, equation in zip(blocks, blocks[1:]):
            if text.role == "text" and equation.role == "equation" and text.bbox and equation.bbox:
                a, b = text.bbox, equation.bbox
                if b[1] < a[1] < a[3] < b[3] and a[2] <= b[0]:
                    cut = _interleaved(text, equation, streams, images)
                    if cut:
                        facts.append((text.locator, "between", cut, equation.locator))
                    else:
                        facts.append((text.locator, "review", 0, "orden de ecuación y prosa"))
        notes = [m[1] for b in blocks if b.role == "footnote" and not b.parent
                 if (m := re.match(r"^\s*(\d+)[.)]\s", "".join(s.text for s in b.spans)))]
        replaced: set[str] = set()

        def register(loc: str, crop: tuple[int, DerivedAsset], kind: str = "inline") -> None:
            nonlocal total
            width, asset = crop
            extras[asset.path] = asset
            total += len(asset.evidence.data)
            _require(total <= 64 * 1024 * 1024, "inline image budget")
            facts.append((loc, kind, width, asset.path))
            replaced.add(loc)

        for b in blocks:
            if b.role not in ("text", "footnote") or b.parent:
                continue
            chars = streams.get(b.locator, [])
            physical = "".join(chr(c.codepoint) for c in chars)
            if (display_candidate(b) and not re.search("[a-z]{4,}", physical)
                    and len(set(re.findall(r"[A-Za-zα-ωΑ-Ω0-9]", physical))
                            & set("".join(s.text for s in b.spans))) >= 2
                    and re.search(r"[({\[]", physical) and re.search(r"[+−=∈]", physical)):
                crop = _formula_region(page, geometry, chars, b.bbox)
                if crop:
                    register(b.locator, crop, "display")
                    facts.append((b.locator, "review", 0, "discrepancia matemática preservada como imagen"))
                    continue
            for i, s in enumerate(b.spans):
                for pos, value in accent_groups(s):
                    run = _physical_run(physical, s.text[:pos], s.text[pos+len(value):])
                    if not run or physical[slice(*run)] not in (
                            value.replace(" ", ""), value.replace(" ", "").replace("'", "").replace("′", "")):
                        continue
                    crop = _formula_region(page, geometry, chars[slice(*run)], None)
                    if crop:
                        register(f"{s.locator}/formula/{pos}", crop)
                        replaced.add(s.locator)
                        facts.append((s.locator, "formula", pos, value))
                        facts.append((s.locator, "review", pos, "discrepancia matemática preservada como imagen"))
                if (s.kind != "math" or s.link_target or not i or b.spans[i-1].kind != "text"
                        or not re.search(r'\\(?:mathscr\b|mathcal\s*\{\s*[a-z]|text\s*\{\s*")', s.text)):
                    continue
                run = _physical_run(physical, b.spans[i-1].text, b.spans[i+1].text if i+1 < len(b.spans) else "")
                if not run:
                    continue
                native = physical[slice(*run)]
                literal = re.sub(r"\\begin\{array\}\s*\{\s*[lcr]\s*\}|\\end\{array\}|\\[A-Za-z]+", "", s.text)
                # An unsupported alphabet or quote can be pictured without guessing
                # its typeface. Require every alphanumeric glyph in the original order.
                symbols = [c for c in native if c.isalnum()]
                if (not symbols or re.search("[a-z]{4,}", native)
                        or symbols != [c for c in literal if c.isalnum()]):
                    continue
                crop = _formula_region(page, geometry, chars[slice(*run)], None)
                if crop:
                    register(s.locator, crop)
                    facts.append((s.locator, "review", 0, "discrepancia matemática preservada como imagen"))
        for b in blocks:
            if b.role != "text" or b.parent or b.locator in replaced:
                continue
            chars = streams.get(b.locator, [])
            physical = "".join(chr(c.codepoint) for c in chars)
            if len(b.spans) == 1 and b.spans[0].locator not in replaced:
                s = b.spans[0]
                if s.kind == "text" and not s.styles and not s.link_target:
                    facts.extend((s.locator, "italic", pos, value) for pos, value in _italic_runs(layer, s.text, chars))
            for i, s in enumerate(b.spans):
                if s.locator in replaced or s.kind != "math" or not i or b.spans[i-1].kind != "text":
                    continue
                prefix = "".join(b.spans[i-1].text.split())[-24:]
                suffix = "".join(b.spans[i+1].text.split())[:24] if i+1 < len(b.spans) else ""
                if len(prefix) < 4 or physical.count(prefix) != 1 or (not suffix and i+1 < len(b.spans)):
                    if _extra_delimiter(s.text, ""):
                        facts.append((s.locator, "review", 0, "delimitador matemático sin ancla única"))
                    continue
                start = physical.index(prefix) + len(prefix)
                if suffix and physical.count(suffix, start) != 1:
                    if _extra_delimiter(s.text, ""):
                        facts.append((s.locator, "review", 0, "delimitador matemático sin ancla única"))
                    continue
                end = physical.index(suffix, start) if suffix else len(chars)
                if end <= start:
                    continue
                part = chars[start:end]
                raised = raised_word(s.text)
                if raised:
                    word, mark = raised
                    boxes = [c.bbox for c in part]
                    base, high = boxes[0], boxes[-1]
                    font = _font(layer, chars[start-1].index)
                    if (physical[start:end] == word+mark and notes.count(mark) == 1 and font and not font[1]
                            and b.spans[i-1].text.endswith(" ") and base and high and high[0] > base[0]
                            and all(_font(layer, c.index) == font for c in part)
                            and all(box and abs(box[3]-base[3]) < (base[3]-base[1])/3
                                    for box in boxes[:len(word)])
                            and all(box and box[3] < (base[1]+base[3])/2 for box in boxes[len(word):])):
                        facts.append((s.locator, "raised", 0, word+":"+mark))
                    else:
                        facts.append((s.locator, "review", 0, "posible llamada dentro de matemática"))
                    continue
                # Compare only a closed, flat alphabet. Never rewrite variables from Unicode.
                simple = re.sub(r"\\(?:mathcal|mathbf|mathrm|mathit)\s*(?=\{)", "", s.text)
                simple = re.sub(r"[\s{}_]", "", simple)
                native = physical[start:end].replace("−", "-")
                flat = bool(re.fullmatch(r"[a-zA-Z0-9()+/=<>.-]+", simple) and
                            re.fullmatch(r"[a-zA-Z0-9()+/=<>.-]+", native) and
                            len(simple) == len(native) and simple != native)
                uncertain = _complex_risk(s.text) and any(
                    v.disposition == "unmapped"
                    for v in geometry.locations[part[0].index:part[-1].index+1])
                structural = _extra_delimiter(s.text, native) or uncertain
                if structural or flat:
                    terminal = ""
                    if (structural and len(native) > 1 and native[-1] in ".,;:"
                            and native[-2] in ")]" and not simple.endswith(native[-1])
                            and suffix and suffix[0].isalpha()):
                        terminal, part = native[-1], part[:-1]
                    run = _bounded_run(geometry, part)
                    # Complex math needs prose on both sides. No position-only match.
                    literal = re.sub(r"\\[a-zA-Z]+|[\s{}^_]", "", s.text)
                    # Do not lose unassigned edge ink or absorb intervening prose.
                    edges = (geometry.locations[chars[start-1].index+1:part[0].index],
                             geometry.locations[chars[end-1].index+1:chars[end].index] if suffix else ())
                    safe = bool(run) and (len(run) == len(part) if not structural else (
                        all(v.disposition in ("space", "generated") for edge in edges for v in edge)
                        and all(word in literal for word in re.findall(r"[A-Za-z]{4,}", native))
                        and len(suffix) >= 4 and b.spans[i+1].kind == "text"
                        and len(native) >= 3 and native[0] in literal and native.rstrip(".,;:")[-1:] in literal))
                    crop = _isolated_math(page, geometry, run, stacked=structural) if safe else None
                    if crop:
                        register(s.locator, crop)
                        if terminal:
                            facts.append((s.locator, "terminal", 0, terminal))
                    reason = "matemática con glifo sin mapa" if uncertain else "discrepancia matemática"
                    facts.append((s.locator, "review", 0, reason +
                                  (" preservada como imagen" if crop else " sin recorte seguro")))

    if not any(b.role in ("text", "header", "footer", "footnote") for b in evidence.blocks):
        return evidence
    for _ in inspect_geometry(evidence, observe=observe):
        pass
    if not facts and not any(b.role in ("header", "footer", "footnote") for b in evidence.blocks):
        return evidence
    return replace(evidence, editorial=tuple(facts), assets=evidence.assets+tuple(extras.values()))


def _code_assets(source: bytes, blocks: list[ObservedBlock]) -> tuple[DerivedAsset, ...]:
    grouped = {b.parent for b in blocks if b.native_kind in _CODE_BODIES.values()}
    if not any(b.role == "code" for b in blocks):
        return ()
    import pypdfium2 as pdfium

    assets: list[DerivedAsset] = []
    total = 0
    with pdfium.PdfDocument(source) as doc:
        for i, block in enumerate(blocks):
            if block.role != "code" and block.native_kind not in _CODE_BODIES.values():
                continue
            if block.locator in grouped:
                continue
            box = block.bbox
            if box is None:
                raise EvidenceError(f"[R5-EXTRACT-001] unsupported code body {block.locator}")
            error = f"unsupported code crop {block.locator}"
            page = doc[block.page_number - 1]
            try:
                png = _crop(page, box, error)
            finally:
                page.close()
            total += len(png)
            _require(total <= 64 * 1024 * 1024, error)
            path = f"code/{i}.png"
            blocks[i] = replace(block, asset_path=path)
            assets.append(DerivedAsset(path, _blob(png)))
    return tuple(assets)


def _physical_box(visible: Box, box: Box) -> Box:
    left, low, right, high = visible
    x, y, r, b = box
    return (left + x*(right-left), high - b*(high-low),
            left + r*(right-left), high - y*(high-low))


def _recover_numbers(source: bytes, blocks: list[ObservedBlock]) -> None:
    """One isolated token, inside its own observed region. Never synthesize a sequence."""
    empty = [i for i, b in enumerate(blocks) if b.role == "page_number" and not b.spans]
    if not empty:
        return
    import pypdfium2 as pdfium
    with pdfium.PdfDocument(source) as doc:
        for i in empty:
            block = blocks[i]
            box = block.bbox
            if not box or block.parent or block.reported_continuation:
                continue
            if any(b.page_number == block.page_number and b is not block and b.bbox
                   and b.bbox[0] < box[2] and b.bbox[2] > box[0]
                   and b.bbox[1] < box[3] and b.bbox[3] > box[1] for b in blocks):
                continue
            with closing(doc[block.page_number - 1]) as page, closing(page.get_textpage()) as layer:
                left, low, right, high = _physical_box(page.get_bbox(), box)
                token = layer.get_text_bounded(left, low, right, high).strip()
                # A clipped substring of a longer label is not an isolated number.
                pad = (high-low) / 2
                if token != layer.get_text_bounded(left-pad, low, right+pad, high).strip():
                    continue
            if token and re.fullmatch(
                    r"[0-9]{1,9}|M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})",
                    token, re.ASCII | re.I):
                span = ObservedSpan(block.locator + "/pdfium", "text", token, (), None, box)
                blocks[i] = replace(block, spans=(span,))


def _gaps(region: Box, excluded: list[Box]) -> list[Box]:
    """Subtract only the actual rectangles occupied by running matter."""
    gaps = [region]
    for x, y, r, b in excluded:
        remaining: list[Box] = []
        for l, t, u, v in gaps:
            if x >= u or r <= l or y >= v or b <= t:
                remaining.append((l, t, u, v))
                continue
            if t < y:
                remaining.append((l, t, u, y))
            if b < v:
                remaining.append((l, b, u, v))
            if l < x:
                remaining.append((l, max(t, y), x, min(b, v)))
            if r < u:
                remaining.append((r, max(t, y), u, min(b, v)))
        gaps = remaining
    return gaps


_GREEK_NAMES = {
    (name.title() if letter.isupper() else name): letter
    for letter in "αβγδεζηθικλμνξοπρστυφχψωΓΔΘΛΞΠΣΥΦΨΩ"
    for name in [unicodedata.name(letter).split()[-1].lower().replace("lamda", "lambda")]
}


def _mixed_prefix(block: ObservedBlock, physical: str) -> bool:
    """Compare flat symbols only for alignment. Never infer their script position."""
    prefix = ""
    for s in block.spans:
        if s.kind == "text":
            prefix += s.text
        elif s.kind == "math":
            term = re.sub(r"\\(?:mathrm|mathbf|mathit)\b", "", s.text)
            term = re.sub(r"\\([A-Za-z]+)", lambda m: _GREEK_NAMES.get(m[1], m[0]), term)
            if not re.fullmatch(r"[A-Za-zα-ωΑ-Ω0-9=+()<> _{}]+", term):
                return False
            prefix += re.sub("[_{}]", "", term)
        else:
            return False
        if len("".join(prefix.split())) >= 24:
            break
    needle = "".join(prefix.split())
    return len(needle) >= 16 and "".join(physical.split()).replace("∆", "Δ").startswith(needle[:48])


def _pdf_boundaries(source: bytes, blocks: tuple[ObservedBlock, ...]) -> tuple[str, ...]:
    """Corroborate both edges from source glyphs, never from generated Markdown."""
    columns = column_breaks(blocks)
    pairs = {**columns, **page_boundaries(blocks)}
    if not pairs:
        return ()
    import pypdfium2 as pdfium

    def normalized(text: str) -> str:
        return " ".join(unicodedata.normalize("NFKC", text).split())

    margins: dict[int, list[Box]] = {}
    floats: dict[int, list[Box]] = {}
    for b in blocks:
        if b.bbox and b.role in ("chart", "table", "figure", "visual_body", "caption"):
            floats.setdefault(b.page_number, []).append(b.bbox)
        if b.bbox and b.role in ("header", "footer", "footnote", "page_number"):
            margins.setdefault(b.page_number, []).append(b.bbox)
    source_pin = hashlib.sha256(source).hexdigest()
    pins: list[str] = []
    with pdfium.PdfDocument(source) as doc:
        for i, j in pairs.items():
            for index in (j, i):
                block = blocks[index]
                if block.bbox is None:
                    break
                x, y, right, bottom = block.bbox
                with closing(doc[block.page_number - 1]) as page, closing(page.get_textpage()) as layer:
                    visible = page.get_bbox()
                    raw = layer.get_text_bounded(*_physical_box(visible, block.bbox))
                    # PDF word-break control between letters, for comparison only.
                    physical = normalized(re.sub(r"(?<=[^\W\d_])\x02(?=[^\W\d_])", "", raw))
                    gap = (x, bottom, right, 1.) if index == j else (x, 0., right, y)
                    band = section_gap(blocks, j, i) if index == i and columns.get(i) == j else None
                    if band is not None:
                        title = blocks[j-1]
                        expected_title = normalized("".join(s.text for s in title.spans))
                        if (not title.bbox or not expected_title or normalized(layer.get_text_bounded(
                                *_physical_box(visible, title.bbox))) != expected_title):
                            break
                        prior = blocks[j-2]
                        prior_text = normalized("".join(s.text for s in prior.spans))
                        if (not prior.bbox or not prior_text or not normalized(layer.get_text_bounded(
                                *_physical_box(visible, prior.bbox))).endswith(prior_text[-80:])):
                            break
                        gap = (x, band, right, y)
                    excluded = list(margins.get(block.page_number, []))
                    if index == i and columns.get(i) == j:
                        excluded.extend(box for box in floats.get(block.page_number, ()) if box[3] <= y)
                    if any(layer.get_text_bounded(l, lo+2, r, hi-2).strip()
                           for rect in _gaps(gap, excluded)
                           for l, lo, r, hi in [_physical_box(visible, rect)] if hi-lo > 4):
                        break
                expected = normalized("".join(s.text for s in block.spans))
                # Interior line wrapping or ligatures need not match away from the join.
                if len(expected) < 16 or not (physical.endswith(expected[-80:]) if index == j
                                              else physical.startswith(expected[:80])):
                    if columns.get(i) != j or not any(s.kind == "math" or s.styles for s in block.spans):
                        break
                    # TeX and glyph strings differ. Require a literal prose anchor at the cut.
                    edge = block.spans[-1 if index == j else 0]
                    anchor = normalized(edge.text)
                    if edge.kind == "text" and len(anchor) >= 10 and (
                            physical.endswith(anchor[-80:]) if index == j else physical.startswith(anchor[:80])):
                        continue
                    if index == j or not _mixed_prefix(block, physical):
                        break
            else:
                pins.append(boundary_pin(source_pin, blocks[j], blocks[i]))
    return tuple(pins)


def adapt_mineru_middle(*, profile: str, digital_layer_declared_reliable: bool,
                        source_pdf: bytes, receipt_json: bytes, expected_receipt_sha256: str,
                        native_json: bytes, official_json: bytes,
                        assets: Mapping[str, bytes]) -> ExtractionEvidence:
    """Adapt a recorded extraction; caller supplies its trusted receipt digest.

    The declaration is a development eligibility assertion, not a detector.
    The receipt binds bytes as reported, not authenticity or scientific fidelity.
    No filesystem writes, provider invocation, or publication occur.
    """
    _require(profile == PROFILE and digital_layer_declared_reliable is True,
             "explicit eligible digital profile required")
    source, receipt = _blob(source_pdf), _blob(receipt_json)
    _require(receipt.sha256 == expected_receipt_sha256, "receipt digest mismatch")
    report = _json(receipt_json)
    _require(report.get("complete") is True and report.get("input_sha256") == source.sha256,
             "source/receipt binding mismatch")
    effective = _object(report.get("effective"), "/effective")
    _require(all(type(effective.get(k)) is type(v) and effective.get(k) == v
                 for k, v in _EFFECTIVE.items()), "unsupported effective profile")
    versions = _object(report.get("installed_versions"), "/installed_versions")
    current = versions.get("mineru") == host.PROVIDER_VERSIONS["mineru"]
    if current:
        _require(all(versions.get(k) == v for k, v in host.PROVIDER_VERSIONS.items())
                 and host.version_digest({k: _string(v, k) for k, v in versions.items()}) == host.VERSIONS_SHA256,
                 "unsupported reported version")
        _require(all(type(effective.get(k)) is type(v) and effective[k] == v
                     for k, v in host.PDF_OPTIONS.items()), "unsupported PDF render options")
    else:
        _require(versions.get("mineru") == "4.2.0" and versions.get("docvortex") == "0.6.21",
                 "unsupported reported version")
    _require(report.get("native_schema") == "docvortex.middle" and
             report.get("native_schema_version") == "2.0", "unsupported receipt schema")
    records: dict[str, dict[str, object]] = {}
    for entry in _array(report.get("artifacts"), "/artifacts"):
        row = _object(entry, "/artifacts")
        path = _string(row.get("path"), "/artifacts")
        _require(path not in records, f"duplicate artifact {path}")
        records[path] = row
    native = _artifact(records, "native_middle.json", native_json)
    official = _artifact(records, "official/middle_json.json", official_json)
    doc, exported = _json(native_json), _json(official_json)
    _require(doc.get("schema") == "docvortex.middle" and doc.get("schema_version") == "2.0"
             and doc.get("is_full_document") is True, "unsupported native document")
    meta = _object(doc.get("metadata"), "/metadata")
    producer = _object(meta.get("producer"), "/metadata/producer")
    _require(meta.get("file_suffix") == "pdf" and producer.get("name") == "mineru" and
             producer.get("version") == versions["mineru"], "native producer mismatch")
    extensions = _object(doc.get("extensions"), "/extensions")
    ext = _object(extensions.get("mineru"), "/extensions/mineru")
    _require(ext.get("tier") == "basic" and ext.get("parse_mode") == "txt", "native profile mismatch")
    pages = _physical_pages(source_pdf)
    info = _object(meta.get("document"), "/metadata/document")
    _require(info.get("page_count_kind") == "physical" and
             _integer(info.get("page_count"), "metadata page_count") == len(pages) and
             _integer(report.get("pages"), "receipt pages") == len(pages), "page count mismatch")
    layout = _object(extensions.get("docvortex_layout"), "/extensions/docvortex_layout")
    _require(_integer(layout.get("version"), "layout version") == 1, "unsupported layout version")
    native_pages = _array(doc.get("pages"), "/pages")
    dimensions = _array(layout.get("pages"), "/layout/pages")
    _require(len(native_pages) == len(dimensions) == len(pages), "incomplete page coverage")
    refs: dict[str, str] = {}
    _compare(doc, exported, "", refs)
    originals = set(refs.values())
    _require(originals <= assets.keys(), "asset set differs from materialization")
    rendered: dict[str, EvidenceBlob] = {}
    paths: dict[str, str] = {}
    for path in sorted(originals):
        blob = _artifact(records, "official/" + path, assets[path])
        target = path
        if current and path.endswith(".webp"):
            target = "rendered/" + blob.sha256 + ".png"
            _require(target in assets, "missing WebP derivative")
            blob = _artifact(records, target, assets[target])
            _require(image_suffix(blob.data) == ".png", "invalid WebP derivative")
        elif current:
            _require(image_suffix(blob.data) == ".jpg", "unsupported provider image")
        paths[path] = target
        rendered[target] = blob
    _require(set(assets) == originals | set(rendered), "asset set differs from materialization")
    refs = {key: paths[path] for key, path in refs.items()}
    materialized = tuple(DerivedAsset(path, blob) for path, blob in rendered.items())
    observations: list[ObservedBlock] = []
    for i, (physical, raw, dims) in enumerate(zip(pages, native_pages, dimensions)):
        row, dim = _object(raw, "/pages"), _object(dims, "/layout/pages")
        _require(row.keys() == {"page_idx", "blocks"} and
                 _integer(row.get("page_idx"), "page_idx") == i and
                 _integer(dim.get("page_idx"), "layout page_idx") == i, "page order mismatch")
        for key, points in (("width_pt", physical.width_pt), ("height_pt", physical.height_pt)):
            # DocVortex 0.8.13 rounds positive point dimensions half up.
            # Geometry continues to use PDFium's unrounded physical dimensions.
            if current:
                whole = int(points)
                matches = _integer(dim.get(key), key) == whole + int(points - whole >= .5)
            else:
                matches = abs(_number(dim.get(key), key) - points) <= 0.01
            _require(matches, "native/physical dimensions mismatch")
        observations.extend(_blocks(row["blocks"], f"/pages/{i}/blocks", physical.number, refs))
    _require(bool(observations), "empty document observations")
    _require({b.locator for b in observations if b.asset_path is not None} == set(refs),
             "unassociated asset references")
    _recover_numbers(source_pdf, observations)
    materialized += _code_assets(source_pdf, observations)
    evidence = ExtractionEvidence(profile, source, receipt, native, official, pages,
                              tuple(observations), materialized, _pdf_boundaries(source_pdf, tuple(observations)))
    return _editorial(evidence) if current else evidence
