"""Synthetic witnesses only. No provider, model, or persisted capture required."""
from dataclasses import replace
from hashlib import sha256

import fitz
import pytest

from core.extraction.coverage import PhysicalCharacter, locate_page
from core.extraction.document_evidence import EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage
from infra.adapters import pdfium_coverage as reader

pytestmark = pytest.mark.unit
FULL = (0., 0., 1., 1.)
CHAR = PhysicalCharacter(0, ord("x"), (.45, .45, .55, .55), False, False, 0)


def block(name, box=FULL, role="text", page=1, parent=None, asset=None):
    return ObservedBlock(name, parent, page, None, role, role, box, None, None,
                         (), None, asset, None)


def locate(*blocks, char=CHAR):
    return locate_page("source", 1, blocks, (char,)).locations[0]


@pytest.mark.parametrize("fraction", [.3, .4, .5, .67])
def test_shared_column_edge_has_no_tie_breaker(fraction):
    left = block("left", (0, 0, fraction, 1))
    right = block("right", (fraction, 0, 1, 1))
    char = replace(CHAR, bbox=(fraction - .01, .1, fraction + .01, .2))
    item = locate(left, right, char=char)
    assert item.disposition == "ambiguous" and item.locators == ("left", "right")
    assert locate(right, left, char=char).disposition == "ambiguous"


@pytest.mark.parametrize("kind", ["figure", "table", "chart", "code"])
def test_only_body_competes_with_adjacent_text(kind):
    container = block("group", role=kind)
    body = block("image", role="visual_body", parent="group", asset="crop")
    note = block("note", role="footnote", parent="group")
    assert locate(container, body).locators == ("image",)
    assert locate(container, body, note).locators == ("image", "note")
    assert locate(container, replace(body, bbox=None)).disposition == "missing_region"


def test_plain_code_has_no_child_and_overlap_is_not_counted_twice():
    listing = block("listing", role="code", asset="code/0.png")
    assert locate(listing).locators == ("listing",)
    item = locate(block("math", role="equation"), block("note", role="footnote"))
    assert (item.disposition, item.locators) == ("ambiguous", ("math", "note"))


def test_partial_contact_is_not_a_match_and_touching_alone_is_not_contact():
    assert locate(block("partial", (0, 0, .51, 1))).disposition == "partial"
    assert locate(block("edge", (0, 0, .46, 1))).disposition == "boundary"
    assert locate(block("touch", (0, 0, .45, 1))).disposition == "unassigned"
    assert locate().disposition == "unassigned"


@pytest.mark.parametrize("box", [None, (0, 0, 0, 1), (0, 1, 1, 0), (-1, 0, 1, 1),
                                  (0, 0, float("nan"), 1), (0, 0, float("inf"), 1)])
def test_missing_region_does_not_prove_omission(box):
    page = locate_page("source", 1, [block("bad", box)], [CHAR])
    assert page.unlocated_blocks == ("bad",)
    assert page.locations[0].disposition == "missing_region"


@pytest.mark.parametrize("change, expected", [
    (dict(render_mode=None), "no_object"), (dict(render_mode=-1), "unknown_mode"),
    (dict(render_mode=3), "unpainted"), (dict(render_mode=7), "unpainted"),
    (dict(generated=True, bbox=None), "generated"), (dict(mapping_error=True), "unmapped"),
    (dict(codepoint=0), "unmapped"), (dict(codepoint=0xFFFD), "unmapped"),
    (dict(codepoint=0xD800), "unmapped"), (dict(codepoint=0xE000), "unmapped"),
    (dict(codepoint=0x110000), "unmapped"), (dict(codepoint=2), "control"),
    (dict(codepoint=0xA0), "space"), (dict(bbox=None), "invalid_box"),
    (dict(bbox=(0, 0, 0, 0)), "invalid_box"), (dict(bbox=(-1, 0, 0, 1)), "outside"),
    (dict(bbox=(0, 0, 1.1, 1)), "clipped"), (dict(bbox=(0, 0, float("nan"), 1)), "invalid_box"),
])
def test_non_comparable_indices_remain_observable(change, expected):
    char = replace(CHAR, **change)
    page = locate_page("source", 1, [block("x")], [char])
    item, = page.locations
    assert (item.character, item.disposition, item.locators) == (char, expected, ())
    assert not page.has_comparable_text


def test_indices_signs_and_multiplicity_survive():
    text = "−11×α²†α"
    chars = tuple(replace(CHAR, index=i, codepoint=ord(c)) for i, c in enumerate(text))
    page = locate_page("source", 1, [block("x")], chars)
    assert tuple(item.character for item in page.locations) == chars
    assert all(item.disposition == "candidate" for item in page.locations)


@pytest.mark.parametrize("blocks, chars", [
    ([block("x", page=2)], [CHAR]), ([block("x"), block("x")], [CHAR]), ([], [CHAR, CHAR]),
])
def test_lineage_errors_are_explicit(blocks, chars):
    with pytest.raises(ValueError, match="R5-GEOM-001"):
        locate_page("source", 1, blocks, chars)


def capture():
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=800)
        page.insert_text((120, 140), "ABC")
        page.insert_text((120, 400), "DEF")
        page.set_cropbox(fitz.Rect(100, 100, 500, 600))
        doc.new_page(width=400, height=500)
        doc.new_page(width=400, height=500).insert_text((20, 40), "ABC")
        data = doc.tobytes()
    src = EvidenceBlob(sha256(data).hexdigest(), data)
    empty = EvidenceBlob(sha256(b"").hexdigest(), b"")
    return ExtractionEvidence("fixture", src, empty, empty, empty,
                              tuple(ObservedPage(i, 400, 500) for i in (1, 2, 3)),
                              (block("a", (.04, .04, .15, .1)), block("c", page=3)), ())


def test_actual_pdf_crop_offset_empty_page_and_missing_paragraph():
    evidence = capture()
    first, blank, last = tuple(reader.inspect_geometry(evidence))
    assert tuple(reader.inspect_geometry(evidence)) == (first, blank, last)
    assert first.source_sha256 == evidence.source.sha256
    assert [p.page_number for p in (first, blank, last)] == [1, 2, 3]
    assert not blank.has_comparable_text and not blank.locations
    assert first.has_comparable_text and last.has_comparable_text
    assert "".join(chr(i.character.codepoint) for i in first.locations if i.locators == ("a",)) == "ABC"
    assert "".join(chr(i.character.codepoint) for i in first.locations
                   if i.disposition == "unassigned") == "DEF"
    assert all(i.locators == ("c",) for i in last.locations)
    no_blocks = tuple(reader.inspect_geometry(replace(evidence, blocks=())))
    assert all(i.disposition == "unassigned" for i in no_blocks[-1].locations)


@pytest.mark.parametrize("mutate", [
    lambda e: replace(e, source=replace(e.source, sha256="wrong")),
    lambda e: replace(e, pages=e.pages[:-1]),
    lambda e: replace(e, pages=e.pages[::-1]),
    lambda e: replace(e, blocks=e.blocks[::-1]),
    lambda e: replace(e, blocks=(block("x", page=4),)),
    lambda e: replace(e, pages=(ObservedPage(1, 600, 800), *e.pages[1:])),
])
def test_reader_rejects_inconsistent_physical_evidence(mutate):
    with pytest.raises(ValueError, match="R5-GEOM-001"):
        tuple(reader.inspect_geometry(mutate(capture())))


def test_native_errors_cannot_masquerade_as_empty_page(monkeypatch):
    monkeypatch.setattr(reader.raw, "FPDFText_IsGenerated", lambda *_: -1)
    with pytest.raises(RuntimeError, match="R5-GEOM-001"):
        tuple(reader.inspect_geometry(capture()))


def test_visible_text_only_against_independent_diagnostic():
    from tools.evaluation.physical_coverage import observe_coverage
    from infra.adapters.mineru_middle import PROFILE

    with fitz.open() as doc:
        page = doc.new_page(width=400, height=500)
        page.insert_text((20, 40), "AB")
        page.insert_text((20, 80), "XYZ", render_mode=3)
        data = doc.tobytes()
    e = replace(capture(), profile=PROFILE, source=EvidenceBlob(sha256(data).hexdigest(), data),
                pages=(ObservedPage(1, 400, 500),), blocks=(block("body"),))
    result, = reader.inspect_geometry(e)
    old, = observe_coverage(e)["pages"]
    assert old["counts"]["one"] == sum(i.disposition == "candidate" for i in result.locations) == 2
    assert old["excluded"]["not_painted_or_unknown_mode"] == sum(
        i.disposition == "unpainted" for i in result.locations) == 3
