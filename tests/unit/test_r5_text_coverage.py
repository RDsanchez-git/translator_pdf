"""Independent witnesses for bidirectional comparison. No model invocation."""
from dataclasses import replace
from hashlib import sha256

import fitz
import pytest

from core.extraction.coverage import PhysicalCharacter, locate_page
from core.extraction.document_evidence import (
    EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage, ObservedSpan,
)
from core.extraction.text_coverage import compare_capture
from infra.adapters.pdfium_coverage import inspect_geometry

pytestmark = pytest.mark.unit
BOX = (0., 0., 1., 1.)
SOURCE = EvidenceBlob("source", b"")
NATIVE = EvidenceBlob("capture", b"")


def block(*parts, name="a", role="text", box=BOX, asset=None):
    spans = tuple(ObservedSpan(f"{name}/{i}", "text" if isinstance(part, str) else part[0],
                               part if isinstance(part, str) else part[1], (), None)
                  for i, part in enumerate(parts))
    return ObservedBlock(name, None, 1, 0, role, role, box, None, None, spans, None, asset, None)


def fixture(text, *blocks):
    evidence = ExtractionEvidence("fixture", SOURCE, SOURCE, NATIVE, SOURCE, (ObservedPage(1, 400, 500),),
                                  blocks, (), ())
    chars = [PhysicalCharacter(i, ord(c), (.2, .2, .3, .3), c.isspace(), False, 0)
             for i, c in enumerate(text)]
    return evidence, locate_page("source", 1, blocks, chars, native_sha256="capture")


def compare(text, *parts):
    evidence, page = fixture(text, block(*parts))
    result, = compare_capture(evidence, [page])
    item, = result.blocks
    return item


@pytest.mark.parametrize("original, extracted", [
    ("First\r\nissue", "First issue"), ("x\u00a0 y", "x y"), ("ﬁeld", "field"),
    ("coﬀee", "coffee"), ("re\u0301sume\u0301", "résumé"), ("gen\x02erality", "generality"),
    ("x² − 1 ≥ 0", "x² − 1 ≥ 0"), ("11×", "11×"),
])
def test_conservative_equivalence(original, extracted):
    assert compare(original, extracted).state == "equal"


@pytest.mark.parametrize("original, extracted, kind", [
    ("first issue", "firstissue", "source_only"), ("firstissue", "first issue", "capture_only"),
    ("It is not true", "It is true", "source_only"), ("1933", "−1933", "capture_only"),
    ("−1", "1", "source_only"), ("2.5%", "25%", "source_only"),
    ("x²", "x2", "replacement"), ("H₂O", "H2O", "replacement"),
    ("ℝ", "R", "replacement"), ("A", "a", "replacement"), ("β", "α", "replacement"),
    ("12%", "12", "source_only"), ("A†", "A", "source_only"),
    ("abc", "abc abc", "possible_duplicate"), ("αα", "α", "source_only"),
    ("A B", "A B B", "possible_duplicate"), ("a-\nb", "ab", "source_only"),
])
def test_direction_signs_multiplicity_and_word_boundaries(original, extracted, kind):
    item = compare(original, extracted)
    assert item.state == "different"
    assert item.differences[0].kind == kind


def test_compensating_changes_and_equal_length_substitutions():
    item = compare("first issue and later results", "other issue and later effects")
    assert item.state == "different" and len(item.differences) >= 2
    assert compare("alpha beta", "beta alpha").state == "different"
    diff, = compare("1.5%", "15%").differences
    assert (diff.source, diff.capture) == ((1, 2), (1, 1))
    assert compare("one two", "one one").state == "different"


def test_limit_repetitive_alignment_without_declaring_success():
    item = compare("ab"*2000, "ba"*2000)
    assert item.state == "different" and len(item.differences) == 1
    assert item.differences[0].source == (0, 4000)


MATH = ("math", r"\alpha")
CODE = ("code", "x()")


@pytest.mark.parametrize("original, parts", [
    ("Let α be", ("Let ", MATH, " be")),
    ("α and β", (MATH, " and ", MATH)),
    ("Use x()", ("Use ", CODE)),
    ("x + y is positive", (MATH, MATH, " is positive")),
    ("p ≤ 1.", ("p ", MATH, ".")),
])
def test_protected_intervals_never_certify_equivalence(original, parts):
    item = compare(original, *parts)
    assert item.state == "anchored_prose" and item.protected_gaps
    assert all(0 <= start < end <= len(original) for start, end in item.protected_gaps)


@pytest.mark.parametrize("original, parts", [
    ("Let be", ("Let", MATH, "be")),
    ("Let α be", ("Assume", MATH, "be")),
    ("α and β and γ", (MATH, "and", MATH)),
    ("A x B", ("A", MATH, "B", MATH, "B")),
    ("A missing entire phrase B", ("A", MATH, "B")),
    ("first A α B", ("A", MATH, "B")),
    ("A α B more", ("A", MATH, "B")),
    ("A α B", ("B", MATH, "A")),
])
def test_ambiguous_missing_or_nonlocal_anchors_abstain(original, parts):
    assert compare(original, *parts).state == "uncertain"


def test_style_boundaries_are_not_word_boundaries():
    assert compare("credit", "cre", "dit").state == "equal"
    assert compare("credit risk", "credit", "risk").state == "different"
    assert compare("α", MATH).state == "protected"


def test_missing_block_unreadable_page_and_ambiguous_ownership():
    e, pg = fixture("Lost")
    result, = compare_capture(e, [pg])
    assert result.unassigned == (0, 1, 2, 3) and not result.blocks
    assert compare("", "Invented").state == "uncertain"
    e, pg = fixture("X", block("X"), block("X", name="b"))
    result, = compare_capture(e, [pg])
    assert result.uncertain == (0,)
    assert all(i.state == "uncertain" and not i.indices for i in result.blocks)
    e, pg = fixture("X", block("X", box=None))
    result, = compare_capture(e, [pg])
    assert not result.unassigned and result.uncertain == (0,)
    assert result.blocks[0].state == "uncertain"


def test_roles_and_recovery_provenance():
    recovered = block("13", role="page_number")
    recovered = replace(recovered, spans=(replace(recovered.spans[0], locator="a/pdfium"),))
    for b, state in [(recovered, "recovered"), (block(role="equation", asset="pic"), "visual"),
                     (block("13", role="reference"), "equal"), (block("14", role="caption"), "different")]:
        e, pg = fixture("13", b)
        report, = compare_capture(e, [pg])
        assert report.blocks[0].state == state


@pytest.mark.parametrize("field", ["source_sha256", "native_sha256", "page_number"])
def test_binding(field):
    e, pg = fixture("X", block("X"))
    with pytest.raises(ValueError, match="R5-COV-001"):
        tuple(compare_capture(e, [replace(pg, **{field: "wrong"})]))


def test_missing_pages_and_foreign_locators():
    e, pg = fixture("X", block("X"))
    for pages in [[], [pg, pg], [replace(pg, locations=(replace(pg.locations[0], locators=("b",)),))]]:
        with pytest.raises(ValueError, match="R5-COV-001"):
            tuple(compare_capture(e, pages))


def test_pdfium_end_to_end_without_text_in_report():
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=500)
        page.insert_text((20, 40), "Sensitive first issue")
        page.insert_text((20, 150), "Missing")
        data = doc.tobytes()
    e, _ = fixture("", block("Sensitive issue", box=(0, 0, 1, .2)))
    e = replace(e, source=EvidenceBlob(sha256(data).hexdigest(), data))
    report, = compare_capture(e, inspect_geometry(e))
    assert tuple(compare_capture(e, inspect_geometry(e))) == (report,)
    assert report.blocks[0].differences[0].kind == "source_only"
    assert len(report.unassigned) == 7
    assert "Sensitive" not in repr(report)


@pytest.mark.parametrize("text", ["\ufffdabc", "abc\ufffd", "a\ufffdbc", "a\x02 2bc"])
def test_uncertain_character_cannot_disappear_to_yield_a_match(text):
    assert compare(text, "abc").state == "uncertain"


def test_painted_character_is_never_reused_across_blocks():
    a = block("one", box=(0, 0, .4, 1))
    b = block("one", name="b", box=(.6, 0, 1, 1))
    e, pg = fixture("one", a, b)
    report, = compare_capture(e, [pg])
    first, second = report.blocks
    assert first.state == "equal" and first.indices == (0, 1, 2)
    assert second.state == "uncertain" and second.indices == ()


def test_contiguous_visual_body_does_not_compete_with_container():
    parent = block(role="figure")
    body = replace(block(name="body", role="visual_body", asset="im.jpg"), parent="a")
    e, pg = fixture("ABC", parent, body)
    report, = compare_capture(e, [pg])
    image, = report.blocks
    assert image.state == "visual" and image.indices == (0, 1, 2)


def test_combined_sentence_loss_and_duplication_same_length():
    item = compare("First. Second. Third.", "Third. Second. Third.")
    assert item.state == "different" and item.differences
