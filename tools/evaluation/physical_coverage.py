"""Read-only spatial observations, never a test of scientific fidelity."""
import math
import unicodedata
from collections import Counter
from contextlib import closing

import pypdfium2 as pdfium
from pypdfium2 import raw

from core.extraction.document_evidence import ExtractionEvidence
from infra.adapters.mineru_middle import PROFILE, EvidenceError


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise EvidenceError(f"[R5-COVERAGE-001] {reason}")


def _intersects(a, b):
    return (max(a[0], b[0]) < min(a[2], b[2])
            and max(a[1], b[1]) < min(a[3], b[3]))


def _visual_report(page, leaves, left, top, width, height):
    """Top-level bounds only. A Form is one envelope in page coordinates."""
    visuals = [b for b in leaves if b.asset_path is not None]
    overlaps = []
    foreign_annotations = []
    seen = set()
    for visual in visuals:
        seen.add(visual.locator)
        for other in leaves:
            if other.locator not in seen and _intersects(visual.bbox, other.bbox):
                overlaps.append([visual.locator, other.locator])
                if (other.role in ("caption", "footnote") and other.parent is not None
                        and visual.parent is not None and visual.parent != other.parent):
                    foreign_annotations.append({"annotation": other.locator, "parent": other.parent,
                                                "visual": visual.locator, "other_parent": visual.parent})
    kinds = {raw.FPDF_PAGEOBJ_IMAGE: "image", raw.FPDF_PAGEOBJ_PATH: "path",
             raw.FPDF_PAGEOBJ_FORM: "form", raw.FPDF_PAGEOBJ_SHADING: "shading"}
    counts = {"outside": 0, "contained": 0, "crossing": 0, "multiple": 0, "unknown": 0}
    findings = []
    for index, obj in enumerate(page.get_objects(max_depth=1)):
        if obj.type not in kinds:
            continue
        record = {"index": index, "kind": kinds[obj.type]}
        try:
            x0, y0, x1, y1 = obj.get_bounds()
            box = ((x0 - left) / width, (top - y1) / height,
                   (x1 - left) / width, (top - y0) / height)
        except pdfium.PdfiumError:
            box = None
        state = "unknown"
        if (box and all(map(math.isfinite, box)) and box[0] < box[2] and box[1] < box[3]):
            hits = [b for b in visuals if _intersects(b.bbox, box)]
            state = "outside" if not hits else "multiple"
            if len(hits) == 1:
                x, y, r, t = hits[0].bbox
                state = ("contained" if x <= box[0] and y <= box[1]
                         and box[2] <= r and box[3] <= t else "crossing")
            record.update(bbox_normalized=box, locators=[b.locator for b in hits])
        counts[state] += 1
        if state != "contained":
            findings.append({**record, "state": state})
    return {"leaf_overlaps": overlaps, "foreign_annotation_overlaps": foreign_annotations,
            "object_counts": counts, "objects": findings}


def _page_report(page, number, leaves):
    left, bottom, right, top = page.get_bbox()
    width, height = right - left, top - bottom
    _require(all(map(math.isfinite, (left, bottom, right, top))) and width > 0 and height > 0,
             "invalid physical page box")
    missing = [block.locator for block in leaves if block.bbox is None]
    report = {"page_number": number, "page_bbox_pt": (left, bottom, right, top),
              "missing_leaf_boxes": missing}
    with closing(page.get_textpage()) as textpage:
        total = textpage.count_chars()
        _require(total >= 0, "invalid character count")
        report["total_indices"] = total
        if missing:
            return {**report, "status": "NOT_EVALUATED_MISSING_BOXES"}
        report["visual_bounds"] = _visual_report(page, leaves, left, top, width, height)
        excluded = Counter()
        counts = {"zero": 0, "one": 0, "multiple": 0}
        anomalies = []
        partial = []
        for index in range(total):
            generated = raw.FPDFText_IsGenerated(textpage.raw, index)
            if generated != 0:
                excluded["generated" if generated == 1 else "generated_query_error"] += 1
                continue
            mapping = raw.FPDFText_HasUnicodeMapError(textpage.raw, index)
            code = raw.FPDFText_GetUnicode(textpage.raw, index)
            if mapping != 0 or not 0 < code <= 0x10ffff:
                excluded["unicode_mapping_or_error"] += 1
                continue
            char = chr(code)
            if char.isspace() or unicodedata.category(char).startswith("C"):
                excluded["space_or_control"] += 1
                continue
            obj = raw.FPDFText_GetTextObject(textpage.raw, index)
            if not obj:
                excluded["no_text_object"] += 1
                continue
            mode = raw.FPDFTextObj_GetTextRenderMode(obj)
            if mode not in (0, 1, 2, 4, 5, 6):
                excluded["not_painted_or_unknown_mode"] += 1
                continue
            try:
                x0, y0, x1, y1 = textpage.get_charbox(index)
            except pdfium.PdfiumError:
                excluded["bbox_error"] += 1
                continue
            if not all(map(math.isfinite, (x0, y0, x1, y1))) or x1 <= x0 or y1 <= y0:
                excluded["degenerate_bbox"] += 1
                continue
            x, y = ((x0 + x1) / 2 - left) / width, (top - (y0 + y1) / 2) / height
            if not (0 <= x <= 1 and 0 <= y <= 1):
                excluded["center_outside_page"] += 1
                continue
            owners = []
            contained = False
            for block in leaves:
                box = block.bbox
                if box is not None and box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                    owners.append(block.locator)
                    contained = (box[0] <= (x0 - left) / width and (x1 - left) / width <= box[2]
                                 and box[1] <= (top - y1) / height and (top - y0) / height <= box[3])
            kind = "zero" if not owners else "one" if len(owners) == 1 else "multiple"
            counts[kind] += 1
            # A tight box crossing a boundary is a signal, not proof of clipping.
            if kind == "one" and not contained:
                partial.append({"index": index, "locator": owners[0]})
            if kind != "one":
                anomalies.append({"index": index, "unicode": code, "character": char,
                                  "bbox_pt": (x0, y0, x1, y1), "center_normalized": (x, y),
                                  "render_mode": mode, "locators": owners})
        eligible = sum(counts.values())
        _require(eligible + sum(excluded.values()) == total, "character accounting mismatch")
        return {**report, "status": "OBSERVED" if eligible else "NO_ELIGIBLE_CHARACTERS",
                "eligible": eligible, "counts": counts, "excluded": dict(excluded),
                "anomalies": anomalies, "partial_single_owner": partial}


def observe_coverage(evidence: ExtractionEvidence) -> dict:
    """Consume already admitted evidence. Box membership does not imply ownership."""
    _require(evidence.profile == PROFILE, "unsupported profile")
    parents = {block.parent for block in evidence.blocks if block.parent is not None}
    pages = []
    try:
        with pdfium.PdfDocument(evidence.source.data) as doc:
            _require(raw.FPDF_GetSecurityHandlerRevision(doc.raw) == -1 and
                     len(doc) == len(evidence.pages) > 0, "source page contract mismatch")
            for index, expected in enumerate(evidence.pages):
                with closing(doc[index]) as page:
                    _require(expected.number == index + 1 and page.get_rotation() == 0,
                             "unsupported page order or rotation")
                    width, height = page.get_size()
                    _require(abs(width - expected.width_pt) <= 0.01 and
                             abs(height - expected.height_pt) <= 0.01, "page dimension mismatch")
                    leaves = [block for block in evidence.blocks if block.page_number == expected.number
                              and block.locator not in parents]
                    pages.append(_page_report(page, expected.number, leaves))
    except EvidenceError:
        raise
    except Exception as exc:
        raise EvidenceError("[R5-COVERAGE-001] cannot inspect physical evidence") from exc
    return {"version": 1, "method": "tight_bbox_center_closed_leaf_boxes",
            "pypdfium2": str(pdfium.PYPDFIUM_INFO), "pdfium": str(pdfium.PDFIUM_INFO),
            "source_sha256": evidence.source.sha256, "native_sha256": evidence.native.sha256,
            "pages": pages, "scientific_admission": "NOT_EVALUATED"}
