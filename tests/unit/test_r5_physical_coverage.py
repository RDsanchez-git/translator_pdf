"""Independent synthetic geometry witnesses, no provider invocation."""
import hashlib
import json
from dataclasses import replace

import fitz
import pytest

from core.extraction.document_evidence import (
    EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage,
)
from infra.adapters.mineru_middle import PROFILE, EvidenceError
from tools.evaluation.physical_coverage import observe_coverage
from tools.evaluation.review_r5_native_capture import review

pytestmark = pytest.mark.unit


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _blob(data):
    return EvidenceBlob(_sha(data), data)


def _pdf(*, blank=False, rotation=0, shifted=False):
    with fitz.open() as doc:
        page = doc.new_page(width=300, height=200)
        if not blank:
            page.insert_text((50, 50), "ALPHA")
            page.insert_text((150, 100), "BETA")
            page.insert_text((50, 150), "HIDDEN", render_mode=3)
        if shifted:
            page.set_cropbox(fitz.Rect(20, 20, 280, 180))
        page.set_rotation(rotation)
        return doc.tobytes()


def _block(name, box, parent=None):
    return ObservedBlock(name, parent, 1, None, "text", "text", box, None,
                         None, (), None, None, None)


def _evidence(*, blank=False, rotation=0, shifted=False):
    source = _blob(_pdf(blank=blank, rotation=rotation, shifted=shifted))
    alpha = (0.1, 0.15, 0.4, 0.3) if not shifted else (0.08, 0.1, 0.35, 0.25)
    beta = (0.45, 0.4, 0.7, 0.55) if not shifted else (0.45, 0.4, 0.7, 0.55)
    w, h = (260, 160) if shifted else (300, 200)
    return ExtractionEvidence(PROFILE, source, _blob(b"receipt"), _blob(b"native"),
                              _blob(b"official"), (ObservedPage(1, w, h),),
                              (_block("alpha", alpha), _block("beta", beta)), ())


def _page(evidence):
    report = observe_coverage(evidence)
    assert report["scientific_admission"] == "NOT_EVALUATED"
    assert report["source_sha256"] == evidence.source.sha256
    assert report["native_sha256"] == evidence.native.sha256
    page = report["pages"][0]
    if "eligible" in page:
        assert page["total_indices"] == page["eligible"] + sum(page["excluded"].values())
    return page


def test_real_characters_covered_and_invisible_excluded():
    page = _page(_evidence())
    assert page["counts"] == {"zero": 0, "one": 9, "multiple": 0}
    assert page["excluded"]["not_painted_or_unknown_mode"] == 6
    assert page["anomalies"] == []


def test_missing_and_duplicate_spatial_regions_are_localized():
    evidence = _evidence()
    alpha, beta = evidence.blocks
    page = _page(replace(evidence, blocks=(alpha,)))
    assert page["counts"] == {"zero": 4, "one": 5, "multiple": 0}
    assert "".join(a["character"] for a in page["anomalies"]) == "BETA"
    assert all(a["locators"] == [] for a in page["anomalies"])
    page = _page(replace(evidence, blocks=(alpha, beta, replace(alpha, locator="copy"))))
    assert page["counts"] == {"zero": 0, "one": 4, "multiple": 5}
    assert "".join(a["character"] for a in page["anomalies"]) == "ALPHA"
    assert all(a["locators"] == ["alpha", "copy"] for a in page["anomalies"])


def test_parent_not_counted_and_content_not_adjudicated():
    evidence = _evidence()
    alpha, beta = evidence.blocks
    parent = _block("group", alpha.bbox)
    grouped = replace(evidence, blocks=(parent, replace(alpha, parent="group"), beta))
    assert _page(grouped) == _page(evidence)
    changed = replace(evidence, blocks=(replace(alpha, literal="invented formula"), beta))
    assert _page(changed) == _page(evidence)


def test_no_eligible_characters_and_missing_boxes_not_pass():
    assert _page(_evidence(blank=True))["status"] == "NO_ELIGIBLE_CHARACTERS"
    evidence = _evidence()
    alpha, beta = evidence.blocks
    page = _page(replace(evidence, blocks=(alpha, replace(beta, bbox=None))))
    assert page["status"] == "NOT_EVALUATED_MISSING_BOXES"
    assert page["missing_leaf_boxes"] == ["beta"]
    assert "counts" not in page
    assert _page(replace(evidence, blocks=()))["counts"]["zero"] == 9


def test_nonzero_page_origin():
    page = _page(_evidence(shifted=True))
    assert page["page_bbox_pt"] == (20, 20, 280, 180)
    assert page["counts"] == {"zero": 0, "one": 9, "multiple": 0}


def test_reject_rotation_and_dimension_mismatch():
    with pytest.raises(EvidenceError, match="rotation"):
        _page(_evidence(rotation=90))
    with pytest.raises(EvidenceError, match="dimension"):
        _page(replace(_evidence(), pages=(ObservedPage(1, 301, 200),)))


def _capture(tmp_path):
    source = _pdf()
    case = tmp_path / "case"
    folder = case / "capture"
    folder.mkdir(parents=True)
    doc = {"schema": "docvortex.middle", "schema_version": "2.0", "is_full_document": True,
           "metadata": {"file_suffix": "pdf", "producer": {"name": "mineru", "version": "4.2.0"},
                        "document": {"page_count": 1, "page_count_kind": "physical"}},
           "extensions": {"mineru": {"tier": "basic", "parse_mode": "txt"},
                          "docvortex_layout": {"version": 1, "pages": [
                              {"page_idx": 0, "width_pt": 300, "height_pt": 200}]}},
           "pages": [{"page_idx": 0, "blocks": [
               {"type": "text", "index": 0, "bbox": [0.1, 0.15, 0.4, 0.3],
                "content": [{"type": "text", "content": "ALPHA"}]}]}]}
    native = json.dumps(doc).encode()
    files = {"source.pdf": source, "native_middle.json": native,
             "official/middle_json.json": native, "official/markdown.md": b"ALPHA",
             "official/structured_content.json": b"[]"}
    for name, data in files.items():
        target = folder / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    pins = {"synthetic": _sha(b"synthetic")}
    helper = _sha(b"helper")
    row = {"complete": True, "input_sha256": _sha(source), "pages": 1,
           "native_schema": "docvortex.middle", "native_schema_version": "2.0",
           "installed_versions": {"mineru": "4.2.0", "docvortex": "0.6.21"},
           "effective": {"tier": "basic", "effort": "medium", "parse_mode": "txt",
                         "image_analysis": True, "model_source": "local", "small_backend": "onnx",
                         "onnx_device": "cpu", "llm_aided_title_leveling": False,
                         "llm_aided_table_merge": False},
           "package_pins": pins, "helper_sha256": helper,
           "artifacts": [{"path": p, "bytes": len(d), "sha256": _sha(d)} for p, d in files.items()]}
    receipt = json.dumps(row).encode()
    (folder / "worker_result.json").write_bytes(receipt)
    log = b"Synthetic"
    (case / "worker.log").write_bytes(log)
    summary = {"case": "synthetic", "status": "COMPLETE", "returncode": 0,
               "active_processes_at_return": 0, "normal_zero_active_verified": True,
               "log_sha256": _sha(log), "input_sha256": _sha(source), "result": row}
    (case / "case_summary.json").write_text(json.dumps(summary))
    aggregate = tmp_path / "aggregate.json"
    data = json.dumps({"status": "CASES_COMPLETE_PENDING_REVIEW", "errors": [], "cases": [summary],
                       "package_pins": pins, "helper_sha256": helper}).encode()
    aggregate.write_bytes(data)
    return case, source, _sha(receipt), aggregate, _sha(data)


def test_review_opt_in_retains_original_report(tmp_path):
    args = _capture(tmp_path.resolve())
    old = review(*args)
    new = review(*args, physical_coverage=True)
    physical = new.pop("physical_coverage")
    assert new == old
    assert old["scientific_admission"] == "NOT_EVALUATED"
    assert physical["pages"][0]["counts"] == {"zero": 4, "one": 5, "multiple": 0}


def test_review_rejects_tampered_capture(tmp_path):
    args = _capture(tmp_path.resolve())
    target = args[0] / "capture/source.pdf"
    target.write_bytes(b"changed")
    with pytest.raises(EvidenceError, match="artifact identity mismatch"):
        review(*args, physical_coverage=True)


def test_cli_coverage_and_exclusive_output(tmp_path):
    import subprocess
    import sys

    case, source, receipt, aggregate, digest = _capture(tmp_path.resolve())
    output = tmp_path / "report.json"
    command = [sys.executable, "-m", "tools.evaluation.review_r5_native_capture",
               str(case), str(case / "capture/source.pdf"), receipt, str(aggregate),
               digest, str(output), "--physical-coverage"]
    subprocess.run(command, check=True, capture_output=True)
    data = output.read_bytes()
    assert json.loads(data)["physical_coverage"]["pages"][0]["counts"]["zero"] == 4
    second = subprocess.run(command, check=False, capture_output=True)
    assert second.returncode != 0
    assert output.read_bytes() == data


@pytest.mark.parametrize("shifted", [False, True])
def test_center_alone_can_hide_clipped_character(shifted):
    evidence = _evidence(shifted=shifted)
    alpha, beta = evidence.blocks
    uncovered = _page(replace(evidence, blocks=(beta,)))
    first = uncovered["anomalies"][0]
    left, _, right, _ = uncovered["page_bbox_pt"]
    x0, _, x1, _ = first["bbox_pt"]
    cut = (x0 + (x1 - x0) / 4 - left) / (right - left)
    clipped = replace(alpha, bbox=(cut, *alpha.bbox[1:]))
    page = _page(replace(evidence, blocks=(clipped, beta)))
    assert page["counts"] == {"zero": 0, "one": 9, "multiple": 0}
    assert page["partial_single_owner"] == [{"index": first["index"], "locator": "alpha"}]
    assert _page(evidence)["partial_single_owner"] == []


@pytest.mark.parametrize("shifted", [False, True])
def test_visual_boundaries_without_text_or_parent_double_count(shifted):
    evidence = _evidence(blank=True, shifted=shifted)
    with fitz.open(stream=evidence.source.data, filetype="pdf") as doc:
        page = doc[0]
        page.draw_rect((40, 40, 60, 60), color=None, fill=(0, 0, 0))
        page.draw_rect((90, 40, 110, 60), color=None, fill=(0, 0, 0))
        page.draw_rect((150, 40, 160, 60), color=None, fill=(0, 0, 0))
        source = _blob(doc.tobytes())
        w, h = page.rect.width, page.rect.height
    parent = _block("group", (0, 0, 100/w, 100/h))
    body = replace(_block("body", parent.bbox, "group"), role="visual_body", asset_path="a.jpg")
    caption = _block("caption", (0, 90/h, 100/w, 120/h), "group")
    adjacent = _block("touching", (100/w, 0, 130/w, 80/h))
    evidence = replace(evidence, source=source, blocks=(parent, body, caption, adjacent))
    page = _page(evidence)
    assert page["status"] == "NO_ELIGIBLE_CHARACTERS"
    report = page["visual_bounds"]
    assert report["leaf_overlaps"] == [["body", "caption"]]
    assert report["object_counts"] == dict(contained=1, crossing=1, outside=1, multiple=0, unknown=0)
    assert [(o["kind"], o["state"], o["locators"]) for o in report["objects"]] == [
        ("path", "crossing", ["body"]), ("path", "outside", [])]
    duplicate = replace(body, locator="second")
    report = _page(replace(evidence, blocks=(body, duplicate)))["visual_bounds"]
    assert report["object_counts"]["multiple"] == 2


def test_raster_crossing_and_form_envelope_are_distinct():
    evidence = _evidence(blank=True)
    with fitz.open(stream=evidence.source.data, filetype="pdf") as doc, fitz.open() as nested:
        page = doc[0]
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 8, 8), 0)
        pix.clear_with(0)
        page.insert_image((90, 40, 110, 60), pixmap=pix)
        nested.new_page(width=50, height=50).draw_rect((5, 5, 20, 20))
        page.show_pdf_page(fitz.Rect(160, 40, 210, 90), nested, 0)
        source = _blob(doc.tobytes())
    body = replace(_block("body", (0, 0, 1/3, 1)), role="equation", asset_path="eq.jpg")
    report = _page(replace(evidence, source=source, blocks=(body,)))["visual_bounds"]
    assert [(o["kind"], o["state"]) for o in report["objects"]] == [
        ("image", "crossing"), ("form", "outside")]


@pytest.mark.parametrize("role", ["caption", "footnote"])
def test_annotation_overlap_never_changes_ownership(role):
    evidence = _evidence(blank=True)
    first = replace(_block("first", (0, 0, .4, .5), "A"), role="visual_body", asset_path="a.jpg")
    second = replace(first, locator="second", parent="B", bbox=(.6, 0, 1, .5))
    note = replace(_block("note", (.3, .4, .7, .6), "A"), role=role)
    for blocks in ((first, note, second), (second, first, note)):
        report = _page(replace(evidence, blocks=blocks))["visual_bounds"]
        assert report["foreign_annotation_overlaps"] == [
            {"annotation": "note", "parent": "A", "visual": "second", "other_parent": "B"}]
        assert note.parent == "A"


@pytest.mark.parametrize("raised,number,expected", [(True, "1", True), (False, "1", False), (True, "2", False)])
def test_pdf_typography_requires_corresponding_note_and_elevation(raised, number, expected):
    from core.extraction.document_evidence import ObservedSpan
    from infra.adapters.mineru_middle import _editorial

    with fitz.open() as doc:
        p = doc.new_page(width=300, height=200)
        p.insert_text((20, 40), "See")
        p.insert_text((48, 40), "Journal", fontname="heit")
        p.insert_text((20, 80), "Equivalent to")
        p.insert_text((87, 75 if raised else 80), "1", fontsize=7)
        p.insert_text((20, 178), number + ". End")
        source = _blob(doc.tobytes())
    spans = (ObservedSpan("a", "text", "Equivalent ", (), None),
             ObservedSpan("b", "math", r"\mathbf{to}^{1}", (), None))
    b = replace(_block("body", (.02, .30, .8, .45)), spans=spans)
    title = replace(_block("title", (.02, .10, .8, .25)),
                    spans=(ObservedSpan("j", "text", "See Journal", (), None),))
    note = replace(_block("note", (.02, .80, .8, .95)), role="footnote",
                   spans=(ObservedSpan("n", "text", number + ". End", (), None),))
    e = replace(_evidence(), source=source, blocks=(title, b, note))
    result = _editorial(e)
    assert result.blocks == e.blocks
    assert ("j", "italic", 4, "Journal") in result.editorial
    assert (("b", "raised", 0, "to:1") in result.editorial) == expected


def test_inline_discrepancy_is_visual_only_when_isolated():
    from core.extraction.document_evidence import ObservedSpan
    from infra.adapters.mineru_middle import _editorial
    with fitz.open() as doc:
        p = doc.new_page(width=300, height=200)
        p.insert_text((20, 40), "Savings x=y-z here")
        data = doc.tobytes()
    spans = (ObservedSpan("p", "text", "Savings ", (), None),
             ObservedSpan("q", "math", r"x=\mathcal{Y}-z", (), None),
             ObservedSpan("r", "text", " here", (), None))
    b = replace(_block("body", (.01, .05, .9, .35)), spans=spans)
    e = replace(_evidence(), source=_blob(data), blocks=(b,))
    result = _editorial(e)
    assert len(result.assets) == 1 and result.assets[0].evidence.data.startswith(b"\x89PNG")
    assert [event[1] for event in result.editorial] == ["inline", "review"]
    b = replace(b, spans=(spans[0], replace(spans[1], text="x=y-z"), spans[2]))
    assert not _editorial(replace(e, blocks=(b,))).assets


def test_interleaved_display_requires_blank_strip_and_glyphs_on_both_sides():
    from core.extraction.coverage import PhysicalCharacter
    from core.extraction.document_evidence import ObservedSpan
    from infra.adapters.mineru_middle import _interleaved, _rgb_png

    text = replace(_block("left", (.1, .25, .25, .35)),
                   spans=(ObservedSpan("s", "text", "so", (), None),))
    eq = replace(_block("eq", (.3, .1, .7, .5)), role="equation", asset_path="visual")
    def glyph(i, c, y):
        return PhysicalCharacter(i, ord(c), (.4, y, .45, y+.01), False, False, 0)
    streams = {"left": [glyph(1, "s", .29), glyph(2, "o", .29)],
               "eq": [glyph(0, "a", .15), glyph(3, "b", .43)]}
    blank = _rgb_png(10, 20, 30, b"\xff"*600)
    assert _interleaved(text, eq, streams, {"visual": blank}) == 500000
    assert _interleaved(text, eq, streams, {"visual": _rgb_png(10, 20, 30, bytes(600))}) is None
    streams["eq"].pop()
    assert _interleaved(text, eq, streams, {"visual": blank}) is None


@pytest.mark.parametrize("failure", ("constraint", "pdfium"))
def test_optional_inline_crop_abstains_without_losing_discrepancy(monkeypatch, failure):
    from core.extraction.document_evidence import ObservedSpan
    import infra.adapters.mineru_middle as adapter
    import pypdfium2 as pdfium

    with fitz.open() as doc:
        page = doc.new_page(width=300, height=200)
        page.insert_text((20, 40), "Savings x=y-z here")
        source = _blob(doc.tobytes())
    b = replace(_block("body", (.01, .05, .9, .35)), spans=(
        ObservedSpan("p", "text", "Savings ", (), None),
        ObservedSpan("q", "math", r"x=\\mathcal{Y}-z", (), None),
        ObservedSpan("r", "text", " here", (), None)))
    evidence = replace(_evidence(), source=source, blocks=(b,))
    def broken_crop(page, box, error):
        if failure == "constraint":
            raise adapter.EvidenceError("[R5-EXTRACT-001] " + error)
        raise pdfium.PdfiumError("local raster render failed")
    monkeypatch.setattr(adapter, "_crop", broken_crop)
    result = adapter._editorial(evidence)
    assert result.blocks == evidence.blocks
    assert result.assets == evidence.assets
    assert ("q", "review", 0, "discrepancia matemática sin recorte seguro") in result.editorial
    assert not any(kind == "inline" for _, kind, _, _ in result.editorial)


def test_optional_inline_crop_does_not_swallow_integrity_errors(monkeypatch):
    from core.extraction.document_evidence import ObservedSpan
    import infra.adapters.mineru_middle as adapter

    with fitz.open() as doc:
        page = doc.new_page(width=300, height=200)
        page.insert_text((20, 40), "Savings x=y-z here")
        source = _blob(doc.tobytes())
    b = replace(_block("body", (.01, .05, .9, .35)), spans=(
        ObservedSpan("p", "text", "Savings ", (), None),
        ObservedSpan("q", "math", r"x=\\mathcal{Y}-z", (), None),
        ObservedSpan("r", "text", " here", (), None)))
    evidence = replace(_evidence(), source=source, blocks=(b,))
    def corrupt_crop(page, box, error):
        raise adapter.EvidenceError("[R5-EXTRACT-001] corrupt custody")
    monkeypatch.setattr(adapter, "_crop", corrupt_crop)
    with pytest.raises(adapter.EvidenceError, match="corrupt custody"):
        adapter._editorial(evidence)
