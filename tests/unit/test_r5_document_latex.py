"""Composition contract; no compiler or scientific acceptance in these tests."""
from dataclasses import replace
from hashlib import sha256
from typing import cast
import re

import pytest

from core.chunking.document_preparation import BlockDecision, prepare_document
from core.chunking.protected_unit import RestoredSpan, RestoredUnit
from core.compiler.rendering.document_latex import Paper, Orientation, Navigation, Columns, render_document, _math, _url, _page_configuration
from core.extraction.document_evidence import (
    DerivedAsset, EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage, ObservedSpan,
)

pytestmark = pytest.mark.unit
PIN = "a" * 64
FORMULA = r"\mathbb { R } ^ { 2 }"
URL = "https://example.org/a"


def blob(data):
    return EvidenceBlob(sha256(data).hexdigest(), data)


def block(index, role, *, parent=None, spans=(), literal=None, asset=None, level=None):
    locator = f"/pages/0/blocks/{index}" if parent is None else parent + f"/content/{index}"
    return ObservedBlock(locator, parent, 1, index, role, role, None, level, None,
                         spans, literal, asset, None)


def span(locator, kind, text, styles=(), target=None):
    return ObservedSpan(locator, kind, text, styles, target)


def prepare(evidence, actions):
    return prepare_document(evidence, source_sha256=evidence.source.sha256,
                            native_sha256=evidence.native.sha256, reference_sha256=PIN,
                            decisions=tuple(BlockDecision(b.locator, a, "test")
                                            for b, a in zip(evidence.blocks, actions, strict=True)),
                            problems=(), scientific_problems=("source finding",))


@pytest.fixture
def subject():
    parent = "/pages/0/blocks/1"
    text = block(0, "heading", level=2, spans=(span("/t", "text", "Heading"),))
    group = block(1, "figure")
    caption = block(0, "caption", parent=parent, spans=(span("/c", "text", "Caption"),
        span("/m", "math", FORMULA), span("/s", "text", "0", ("subscript",)),
        span("/l", "text", URL, target=URL)))
    visual = block(1, "visual_body", parent=parent, literal="", asset="image.jpg")
    folio = block(2, "page_number", spans=(span("/f", "text", "91"),))
    evidence = ExtractionEvidence("test", blob(b"source"), blob(b"receipt"), blob(b"native"),
        blob(b"materialized"), (ObservedPage(1, 600, 800),), (text, group, caption, visual, folio),
        (DerivedAsset("image.jpg", blob(b"\xff\xd8\xfftest\xff\xd9")),))
    document = prepare(evidence, ("translate", "group", "translate", "preserve", "preserve"))
    a, b = document.require_complete_units()
    objectives = ("b" * 64, "c" * 64)
    restored = (RestoredUnit(a.digest, objectives[0], (RestoredSpan("text", "Título"),)),
                RestoredUnit(b.digest, objectives[1], (RestoredSpan("text", r"50% $x$ \input "),
                    RestoredSpan("math", FORMULA, "/m", 0), RestoredSpan("subscript", "0", "/s", 1),
                    RestoredSpan("link", URL, "/l", 2))))
    return document, restored, objectives


def test_document(subject):
    document, restored, objectives = subject
    tex = render_document(document, restored, objectives)
    assert tex.count("% source ") == 5
    assert r"\subsection*{Título}" in tex
    assert r"50\% \$x\$ \textbackslash{}input " in tex
    assert r"\(" + FORMULA + r"\)\textsubscript{0}\url{" + URL + "}" in tex
    assert "assets/" + document.evidence.assets[0].evidence.sha256 + ".jpg" in tex
    assert tex.index(r"\begin{samepage}") < tex.index(r"\url{") < tex.index(r"\includegraphics") < tex.index(r"\end{samepage}")
    assert "Folio de origen: 91" in tex
    assert document.scientific_problems == ("source finding",)


@pytest.mark.parametrize("indices", [(0,), (0, 1, 1), (1, 0)])
def test_unit_coverage(subject, indices):
    doc, restored, objectives = subject
    with pytest.raises(ValueError):
        render_document(doc, tuple(restored[i] for i in indices), objectives)


@pytest.mark.parametrize("field, value", [("unit_digest", PIN), ("objective_digest", PIN),
    ("scientific_admission", "PASS")])
def test_identity(subject, field, value):
    doc, restored, objectives = subject
    with pytest.raises(ValueError):
        render_document(doc, (restored[0], replace(restored[1], **{field: value})), objectives)


@pytest.mark.parametrize("change", [{"text": "X"}, {"locator": "/other"}, {"occurrence": False},
    {"occurrence": 1}, {"kind": "subscript"}])
def test_protected_binding(subject, change):
    doc, restored, objectives = subject
    spans = restored[1].spans
    with pytest.raises(ValueError):
        render_document(doc, (restored[0], replace(restored[1], spans=(spans[0], replace(spans[1], **change), *spans[2:]))), objectives)


@pytest.mark.parametrize("indices", [(0, 1, 2), (0, 2, 1, 3), (0, 1, 1, 2, 3)])
def test_protected_coverage(subject, indices):
    doc, restored, objectives = subject
    with pytest.raises(ValueError):
        render_document(doc, (restored[0], replace(restored[1], spans=tuple(restored[1].spans[i] for i in indices))), objectives)


@pytest.mark.parametrize("asset_change", ["missing", "hash", "format"])
def test_asset(subject, asset_change):
    doc, restored, objectives = subject
    asset = doc.evidence.assets[0]
    if asset_change == "missing":
        assets = ()
    elif asset_change == "hash":
        assets = (replace(asset, evidence=replace(asset.evidence, data=b"changed")),)
    else:
        assets = (replace(asset, evidence=blob(b"not jpeg")),)
    with pytest.raises(ValueError):
        render_document(replace(doc, evidence=replace(doc.evidence, assets=assets)), restored, objectives)


def test_intercalated_group(subject):
    doc, restored, objectives = subject
    indices = (0, 1, 2, 4, 3)
    with pytest.raises(ValueError, match="noncontiguous"):
        render_document(replace(doc, blocks=tuple(doc.blocks[i] for i in indices),
                       evidence=replace(doc.evidence, blocks=tuple(doc.evidence.blocks[i] for i in indices))), restored, objectives)


def test_orphan_group(subject):
    doc, restored, objectives = subject
    with pytest.raises(ValueError):
        render_document(replace(doc, blocks=doc.blocks[:1] + doc.blocks[2:],
                       evidence=replace(doc.evidence, blocks=doc.evidence.blocks[:1] + doc.evidence.blocks[2:])), restored, objectives)


@pytest.mark.parametrize("math", [FORMULA, r"\pi _ { L } ( { \pmb x } )", r"\left\{\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}\right\}"])
def test_math_preserves_literal(math):
    assert _math(math) == r"\(" + math + r"\)"


@pytest.mark.parametrize("math", [r"\input{file}", r"\write18{x}", r"x%comment", r"x^^5c", r"x$y", r"x\)",
    r"x{", r"\left(x\right]", r"\right)", r"\begin{matrix}1\end{matrix}",
    r"\begin{bmatrix}1", r"\begin{bmatrix}1 & 2 \\ 3\end{bmatrix}", r"\begin{bmatrix}1 & \end{bmatrix}",
    r"x&y", "x\ny"])
def test_math_rejects(math):
    with pytest.raises(ValueError):
        _math(math)


@pytest.mark.parametrize("url", ["file:///etc/passwd", "https://x/a%20b", "https://x/}\\input{x}", "https://u@x", "https://x/a b"])
def test_url_rejects(url):
    with pytest.raises(ValueError):
        _url(url)


def test_canonical_page_and_caption(subject):
    tex = render_document(*subject)
    assert r"\documentclass[11pt,a4paper]{article}" in tex
    assert r"\usepackage[a4paper,margin=25mm]{geometry}" in tex
    assert r"\setlength{\parindent}{0pt}" in tex
    assert r"\setlength{\parskip}{.5\baselineskip}" in tex
    assert r"\pagestyle{plain}" in tex
    assert r"{\small 50\%" in tex
    assert r"\url{" + URL + r"}\par}" in tex
    assert r"{\small Folio de origen: 91\par}" in tex
    assert r"\caption{" not in tex and r"\footnote{" not in tex
    assert tex == render_document(*subject)


@pytest.mark.parametrize("role,prefix,suffix", [
    ("header", r"{\footnotesize\textit{Cabecera de origen: }", r"\par}"),
    ("footer", r"{\footnotesize\textit{Pie de origen: }", r"\par}"),
    ("aside", r"{\footnotesize\textit{Anotación lateral de origen: }", r"\par}"),
    ("footnote", r"{\footnotesize ", r"\par}"),
    ("reference", "", r"\par"),
    ("text", "", r"\par"),
])
def test_role_presentation_preserves_restored_content(subject, role, prefix, suffix):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], role=role, native_kind=role, reported_level=None),
              *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    assert prefix + "Título" + suffix in tex
    assert tex.count("Título") == 1
    assert tex.index("Título") < tex.index(r"\begin{samepage}")
    assert r"\footnote{" not in tex and r"\caption{" not in tex


@pytest.mark.parametrize("bbox,width", [
    ((.2, .1, .5, .4), "180.000000"),
    ((0., 0., 1., 1.), "453.543307"),
])
def test_visual_width_uses_physical_page_and_body_limit(subject, bbox, width):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=bbox), doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    assert rf"\includegraphics[width={width}bp,height=\textheight,keepaspectratio]" in tex
    assert "source bbox absent" not in tex
    assert tex.count(doc.evidence.assets[0].evidence.sha256 + ".jpg") == 1


def test_equation_width_distinct_from_figure(subject):
    doc, restored, objectives = subject
    visual = replace(doc.evidence.blocks[3], bbox=(.2, .2, .6, .4))
    equation = replace(block(3, "equation", literal="x^2", asset="eq.jpg"), bbox=(.2, .4, .3, .45))
    ev = replace(doc.evidence, blocks=(*doc.evidence.blocks[:3], visual, doc.evidence.blocks[4], equation),
                 assets=(*doc.evidence.assets, DerivedAsset("eq.jpg", blob(b"\xff\xd8\xffeq\xff\xd9"))))
    doc = prepare(ev, (*tuple(b.decision.action for b in doc.blocks), "preserve"))
    tex = render_document(doc, restored, objectives)
    assert r"width=240.000000bp,height=\textheight,keepaspectratio" in tex
    assert r"width=60.000000bp,height=\textheight,keepaspectratio" in tex
    assert tex.count(r"\includegraphics[") == 2
    assert r"height=.32\textheight" not in tex


def test_absent_visual_bbox_retains_diagnostic_bound(subject):
    tex = render_document(*subject)
    assert tex.count("% visual scale: source bbox absent; development bound") == 1
    assert r"\includegraphics[width=\linewidth,height=.32\textheight,keepaspectratio]" in tex


@pytest.mark.parametrize("bbox", [
    (.2, .1, .2, .4), (.3, .1, .2, .4), (-.1, .1, .5, .4), (.2, .1, 1.1, .4),
    (.2, .4, .5, .1), (.2, .1, .5, 1.1), (float("nan"), .1, .5, .4),
    (.2, .1, .5, float("inf")),
])
def test_invalid_visual_bbox_rejected(subject, bbox):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=bbox), doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    with pytest.raises(ValueError, match="invalid visual bbox"):
        render_document(doc, restored, objectives)


@pytest.mark.parametrize("width,height", [(0, 800), (-600, 800), (600, 0), (600, float("nan")), (float("inf"), 800)])
def test_invalid_physical_page_rejected_for_visual_width(subject, width, height):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(.2, .1, .5, .4)), doc.evidence.blocks[4])
    ev = replace(doc.evidence, blocks=blocks, pages=(ObservedPage(1, width, height),))
    doc = prepare(ev, tuple(b.decision.action for b in doc.blocks))
    with pytest.raises(ValueError, match="invalid visual page geometry"):
        render_document(doc, restored, objectives)



def test_common_typography_and_language(subject):
    tex = render_document(*subject)
    assert tex.startswith(r"\pdfmapfile{=cm-super-t1.map}")
    assert r"\pdfmapfile{=cm-super-ts1.map}" in tex
    assert r"\usepackage[T1]{fontenc}" in tex
    assert r"\input{glyphtounicode.tex}" in tex
    assert r"\pdfgentounicode=1" in tex
    assert r"\usepackage[spanish,es-noshorthands,es-nodecimaldot,es-nolayout]{babel}" in tex
    assert r"\usepackage[unicode,hidelinks]{hyperref}" in tex
    assert r"\hypersetup{pdflang={es}}" in tex
    for penalty in ("clubpenalty", "widowpenalty", "displaywidowpenalty"):
        assert "\\" + penalty + "=10000" in tex


def test_plain_heading_navigation(subject):
    tex = render_document(*subject)
    assert r"\subsection*{Título}" + "\n" + r"\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}" in tex
    assert tex.count(r"\pdfbookmark[") == 1


def test_protected_heading_stays_visible_without_unsafe_bookmark(subject):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], spans=(span("/t", "text", "Heading "), span("/tm", "math", FORMULA))),
              *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    unit = doc.require_complete_units()[0]
    first = RestoredUnit(unit.digest, objectives[0], (RestoredSpan("text", "Título "), RestoredSpan("math", FORMULA, "/tm", 0)))
    tex = render_document(doc, (first, restored[1]), objectives)
    assert r"\subsection*{Título \(" + FORMULA + r"\)}" in tex
    assert "% navigation: heading PDF string not supported" in tex
    assert r"\pdfbookmark[" not in tex


@pytest.mark.parametrize("role", ["header", "footer", "aside", "footnote"])
def test_auxiliary_block_retains_position_and_small_type(subject, role):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], role=role, native_kind=role, reported_level=None), *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    assert tex.index(r"\begin{sourceauxiliary}") < tex.index("Título") < tex.index(r"\end{sourceauxiliary}") < tex.index(r"\begin{samepage}")
    assert tex.count("Título") == 1 and r"\footnotesize" in tex
    assert r"\footnote{" not in tex
    if role == "footnote":
        assert "Nota de origen: " in tex


def test_group_note_keeps_existing_association(subject):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:2], replace(doc.evidence.blocks[2], role="footnote", native_kind="footnote"), *doc.evidence.blocks[3:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    assert tex.index(r"\begin{samepage}") < tex.index(r"{\footnotesize 50\%") < tex.index(r"\includegraphics") < tex.index(r"\end{samepage}")
    assert r"\begin{sourceauxiliary}" not in tex
    assert "Nota de origen:" not in tex


def test_compact_auxiliary_environment_is_local(subject):
    tex = render_document(*subject)
    assert r"\newenvironment{sourceauxiliary}" in tex
    assert r"\list{}{\rightmargin\leftmargin" in tex
    assert r"\setlength{\topsep}{.25\baselineskip}" in tex
    for length in ("partopsep", "parsep", "itemsep"):
        assert r"\setlength{" + "\\" + length + "}{0pt}" in tex
    assert r"\setlength{\parskip}{.5\baselineskip}" in tex
    assert r"\vspace" not in tex


def test_complete_delimiter_unicode_mappings(subject):
    tex = render_document(*subject)
    expected = {
        "bracketleftbigg": "005B", "bracketrightbigg": "005D",
        "braceleftbigg": "007B", "bracerightbigg": "007D",
    }
    assert tex.count(r"\pdfglyphtounicode{") == len(expected)
    for glyph, code in expected.items():
        command = r"\pdfglyphtounicode{" + glyph + "}{" + code + "}"
        assert tex.index(r"\input{glyphtounicode.tex}") < tex.index(command) < tex.index(r"\pdfgentounicode=1")


def test_document_title_has_distinct_presentation(subject):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], role="document_title", native_kind="doc_title",
                      reported_level=1), *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    bookmark = r"\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}"
    visible = r"{\LARGE\bfseries \leavevmode" + bookmark + r"Título\par}"
    assert r"\begin{center}" + "\n" + visible + "\n" + r"\end{center}" in tex
    assert tex.replace(bookmark, "").count("Título") == 1
    assert r"\section*{Título}" not in tex and r"\subsection*{Título}" not in tex
    assert tex.index("% source /pages/0/blocks/0") < tex.index(visible) < tex.index(r"\begin{samepage}")
    assert r"\subsection*{Título}" in render_document(*subject)


def test_protected_document_title_retains_literal(subject):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], role="document_title", native_kind="doc_title",
                      reported_level=1, spans=(span("/t", "text", "Heading "), span("/tm", "math", FORMULA))),
              *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    unit = doc.require_complete_units()[0]
    first = RestoredUnit(unit.digest, objectives[0], (RestoredSpan("text", "Título "), RestoredSpan("math", FORMULA, "/tm", 0)))
    tex = render_document(doc, (first, restored[1]), objectives)
    assert r"{\LARGE\bfseries Título \(" + FORMULA + r"\)\par}" in tex
    assert r"\pdfbookmark[" not in tex
    assert "% navigation: heading PDF string not supported" in tex


@pytest.mark.parametrize("level", [None, 0, 4])
def test_document_title_rejects_unsupported_level(subject, level):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], role="document_title", native_kind="doc_title",
                      reported_level=level), *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    with pytest.raises(ValueError, match="unsupported heading level"):
        render_document(doc, restored, objectives)


@pytest.mark.parametrize("bbox,a4_width,letter_width", [
    ((.2, .1, .5, .4), "180.000000", "180.000000"),
    ((0., 0., 1., 1.), "453.543307", "470.267717"),
])
def test_explicit_paper_preserves_common_composition(subject, bbox, a4_width, letter_width):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=bbox), doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    a4 = render_document(doc, restored, objectives)
    assert a4 == render_document(doc, restored, objectives, paper="a4")
    letter = render_document(doc, restored, objectives, paper="letter")
    assert r"\documentclass[11pt,letterpaper]{article}" in letter
    assert r"\usepackage[letterpaper,margin=25mm]{geometry}" in letter
    assert rf"\includegraphics[width={letter_width}bp,height=\textheight,keepaspectratio]" in letter
    assert letter.replace("letterpaper", "a4paper").replace(
        "width=" + letter_width + "bp", "width=" + a4_width + "bp") == a4


@pytest.mark.parametrize("invalid", ["unknown", r"a4paper]{article}\input{x}"])
def test_unsupported_paper_is_rejected(subject, invalid):
    with pytest.raises(ValueError, match="unsupported paper"):
        render_document(*subject, paper=cast(Paper, invalid))


@pytest.mark.parametrize("paper,width,height", [
    ("a4", 210, 297), ("a5", 148, 210), ("b5", 176, 250),
    ("letter", 215.9, 279.4), ("legal", 215.9, 355.6), ("executive", 184.15, 266.7),
])
@pytest.mark.parametrize("orientation", ["portrait", "landscape"])
def test_native_paper_options_and_asset_limit(subject, paper, width, height, orientation):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(0., 0., 1., 1.)),
              doc.evidence.blocks[4])
    ev = replace(doc.evidence, blocks=blocks, pages=(ObservedPage(1, 2000, 2000),))
    doc = prepare(ev, tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, paper=paper, orientation=orientation,
                          font_size=12, margin_mm=20)
    suffix = ",landscape" if orientation == "landscape" else ""
    effective = height if orientation == "landscape" else width
    cap = (effective - 40) * 72 / 25.4
    assert rf"\documentclass[12pt,{paper}paper{suffix}]{{article}}" in tex
    assert rf"\usepackage[{paper}paper{suffix},margin=20mm]{{geometry}}" in tex
    assert rf"\includegraphics[width={cap:.6f}bp,height=\textheight,keepaspectratio]" in tex
    assert tex.count("% source ") == len(doc.blocks)
    assert tex.count(doc.evidence.assets[0].evidence.sha256 + ".jpg") == 1
    assert r"\subsection*{Título}" in tex


@pytest.mark.parametrize("orientation,width,height", [
    ("portrait", 120.123456, 841), ("landscape", 841, 120.123456),
])
def test_custom_paper_dimensions(orientation, width, height):
    cls, geo, cap = _page_configuration((120.123456, 841), orientation, 10, 15)
    assert cls == "10pt"
    assert geo == f"paperwidth={width:.6f}mm,paperheight={height:.6f}mm,margin=15mm"
    assert cap == pytest.approx((width - 30) * 72 / 25.4)


def test_explicit_canonical_configuration_is_identical(subject):
    assert render_document(*subject) == render_document(
        *subject, paper="a4", orientation="portrait", font_size=11, margin_mm=25)


@pytest.mark.parametrize("paper,orientation,font_size,margin,reason", [
    ("a4", "diagonal", 11, 25, "unsupported orientation"),
    ("a4", "portrait", True, 25, "unsupported font size"),
    ("a4", "portrait", 9, 25, "unsupported font size"),
    ("a4", "portrait", 11, True, "unsupported margin"),
    ("a4", "portrait", 11, 14, "unsupported margin"),
    ("a4", "portrait", 11, 41, "unsupported margin"),
    ((True, 200), "portrait", 11, 25, "unsupported paper dimensions"),
    ((float("nan"), 200), "portrait", 11, 25, "unsupported paper dimensions"),
    ((200, float("inf")), "portrait", 11, 25, "unsupported paper dimensions"),
    ((200, 199), "portrait", 11, 25, "unsupported paper dimensions"),
    ((99, 200), "portrait", 11, 25, "unsupported paper dimensions"),
    ((200, 1501), "portrait", 11, 25, "unsupported paper dimensions"),
    ((120.1234567, 200), "portrait", 11, 25, "unsupported paper dimensions"),
    ("a5", "portrait", 11, 40, "insufficient page body"),
    ((100, 200), "portrait", 11, 16, "insufficient page body"),
])
def test_invalid_page_configuration(paper, orientation, font_size, margin, reason):
    with pytest.raises(ValueError, match=reason):
        _page_configuration(cast(Paper, paper), cast(Orientation, orientation), font_size, margin)


@pytest.mark.parametrize("levels,expected", [
    ((1, 2, 3, 2, 3, 1, 2), (0, 1, 2, 1, 2, 0, 1)),
    ((2, 3, 2, 3), (0, 1, 0, 1)),
    ((1, 3, 2, 3), (0, 0, 0, 1)),
    ((3, 3, 1), (0, 0, 0)),
    ((1, 2, -3, 3, 2, 3), (0, 1, 0, 0, 1)),
    ((1, 2, 0, 3, 2, 3), (0, 1, 0, 0, 0, 1)),
    ((1, -2, 3, 3, 1), (0, 0, 0, 0)),
])
def test_hierarchical_navigation_observed_levels(subject, levels, expected):
    doc, _, _ = subject
    blocks = tuple(block(i, "document_title" if level == 0 else "heading",
                         level=abs(level) or 1,
                         spans=(span(f"/t{i}", "text", "Heading"),) +
                         ((span(f"/m{i}", "math", FORMULA),) if level < 0 else ()))
                   for i, level in enumerate(levels))
    doc = prepare(replace(doc.evidence, blocks=blocks, assets=()), ("translate",) * len(blocks))
    units = doc.require_complete_units()
    objectives = tuple(f"{i + 1:064x}" for i in range(len(blocks)))
    restored = tuple(RestoredUnit(u.digest, o, (RestoredSpan("text", "Título"),) +
                     ((RestoredSpan("math", FORMULA, f"/m{i}", 0),) if levels[i] < 0 else ()))
                     for i, (u, o) in enumerate(zip(units, objectives, strict=True)))
    flat = render_document(doc, restored, objectives)
    assert flat == render_document(doc, restored, objectives, navigation="flat")
    hierarchical = render_document(doc, restored, objectives, navigation="hierarchical")
    marks = re.findall(r"\\pdfbookmark\[(\d+)\]\{Título\}\{([^}]+)\}", hierarchical)
    assert tuple(int(depth) for depth, _ in marks) == expected
    assert tuple(dest for _, dest in marks) == tuple(
        f"r5.heading.pages.0.blocks.{i}" for i, level in enumerate(levels) if level >= 0)
    assert hierarchical.count("% source ") == len(blocks)
    assert hierarchical.count(FORMULA) == sum(level < 0 for level in levels)
    assert re.sub(r"\\pdfbookmark\[\d+\]", lambda _: r"\pdfbookmark[0]", hierarchical) == flat


def test_invalid_navigation_rejected(subject):
    with pytest.raises(ValueError, match="unsupported navigation"):
        render_document(*subject, navigation=cast(Navigation, "auto"))


@pytest.mark.parametrize("paper,orientation,margin,gap,expected_width", [
    ("a4", "portrait", 25, 10, 75),
    ("a4", "landscape", 25, 8, 119.5),
    ((300, 400), "portrait", 30, 15, 112.5),
])
def test_two_column_asset_limit(subject, paper, orientation, margin, gap, expected_width):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(0., 0., 1., 1.)),
              doc.evidence.blocks[4])
    ev = replace(doc.evidence, blocks=blocks, pages=(ObservedPage(1, 2000, 2000),))
    doc = prepare(ev, tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, paper=paper, orientation=orientation,
                          margin_mm=margin, columns=2, column_gap_mm=gap)
    assert ",twocolumn]{article}" in tex
    assert rf"\setlength{{\columnsep}}{{{gap}mm}}" in tex
    cap = expected_width * 72 / 25.4
    assert rf"\includegraphics[width={cap:.6f}bp,height=\textheight,keepaspectratio]" in tex
    assert tex.count("% source ") == len(doc.blocks)
    assert tex.count(doc.evidence.assets[0].evidence.sha256 + ".jpg") == 1
    assert tex.index(r"\begin{samepage}") < tex.index(r"\includegraphics") < tex.index(r"\end{samepage}")
    assert r"\(" + FORMULA + r"\)" in tex


def test_two_columns_default_and_narrow_asset(subject):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(.2, .1, .3, .4)),
              doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, columns=2)
    assert tex == render_document(doc, restored, objectives, columns=2, column_gap_mm=10)
    assert r"\includegraphics[width=60.000000bp,height=\textheight,keepaspectratio]" in tex
    assert render_document(*subject, columns=1) == render_document(*subject)
    assert r"width=\linewidth,height=.32\textheight,keepaspectratio" in render_document(*subject, columns=2)


@pytest.mark.parametrize("columns,gap,reason", [
    (True, None, "unsupported columns"),
    (0, None, "unsupported columns"),
    (3, None, "unsupported columns"),
    (1, 10, "unsupported column gap"),
    (2, True, "unsupported column gap"),
    (2, 4, "unsupported column gap"),
    (2, 21, "unsupported column gap"),
    (2, 10.5, "unsupported column gap"),
])
def test_invalid_column_configuration(columns, gap, reason):
    with pytest.raises(ValueError, match=reason):
        _page_configuration("a4", "portrait", 11, 25, columns=cast(Columns, columns), column_gap_mm=gap)


def test_insufficient_column_width_rejected(subject):
    with pytest.raises(ValueError, match="insufficient column width"):
        render_document(*subject, paper="a5", columns=2)


@pytest.mark.parametrize("two_sided", [False, True])
@pytest.mark.parametrize("columns,expected", [(1, 160), (2, 75)])
def test_independent_margins_binding_and_columns(subject, two_sided, columns, expected):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(0., 0., 1., 1.)),
              doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, paper=(210, 300), margin_mm=(15, 25, 30, 35),
                          binding_mm=10, two_sided=two_sided, columns=columns)
    assert "left=15mm,right=25mm,top=30mm,bottom=35mm,bindingoffset=10mm" in tex
    assert tex.count(",twoside") == (2 if two_sided else 0)
    assert rf"\includegraphics[width={expected * 72 / 25.4:.6f}bp,height=\textheight,keepaspectratio]" in tex
    assert tex.count("% source ") == len(doc.blocks)


@pytest.mark.parametrize("style,native", [("plain", "plain"), ("empty", "empty"), ("header-number", "myheadings")])
@pytest.mark.parametrize("numbering", ["arabic", "roman", "Roman"])
def test_generated_page_style_does_not_replace_source_folio(subject, style, native, numbering):
    tex = render_document(*subject, page_style=style, page_numbering=numbering)
    assert r"\pagestyle{" + native + "}" in tex
    assert (r"\pagenumbering{" + numbering + "}" in tex) == (numbering != "arabic")
    assert r"{\small Folio de origen: 91\par}" in tex
    assert r"\markboth{" not in tex and r"\markright{" not in tex


@pytest.mark.parametrize("alignment,command", [("normal", ""), ("center", r"\centering"), ("left", r"\raggedright")])
@pytest.mark.parametrize("size", ["small", "footnotesize", "normalsize"])
def test_caption_typography_is_local(subject, alignment, command, size):
    default = render_document(*subject)
    tex = render_document(*subject, caption_alignment=alignment, caption_size=size)
    prefix = "{\\" + size + command + " 50\\%"
    assert prefix in tex
    assert tex.replace(prefix, r"{\small 50\%", 1) == default
    assert tex.index(r"\begin{samepage}") < tex.index(prefix) < tex.index(r"\end{samepage}")


@pytest.mark.parametrize("kwargs,reason", [
    ({"margin_mm": (15, 25, 30)}, "unsupported margin"),
    ({"margin_mm": [15, 25, 30, 35]}, "unsupported margin"),
    ({"margin_mm": (15, True, 30, 35)}, "unsupported margin"),
    ({"margin_mm": (15, 25, 30, 41)}, "unsupported margin"),
    ({"binding_mm": True}, "unsupported binding margin"),
    ({"binding_mm": -1}, "unsupported binding margin"),
    ({"binding_mm": 21}, "unsupported binding margin"),
    ({"two_sided": 1}, "unsupported sidedness"),
    ({"paper": (100, 200), "margin_mm": (15, 15, 15, 15), "binding_mm": 1}, "insufficient page body"),
    ({"columns": 2, "binding_mm": 11}, "insufficient column width"),
    ({"page_style": r"plain}\input{x}"}, "unsupported page style"),
    ({"page_numbering": "alph"}, "unsupported page numbering"),
    ({"caption_alignment": "right"}, "unsupported caption alignment"),
    ({"caption_size": "tiny"}, "unsupported caption size"),
])
def test_invalid_editorial_configuration(subject, kwargs, reason):
    with pytest.raises(ValueError, match=reason):
        render_document(*subject, **kwargs)


def test_explicit_editorial_defaults_identical(subject):
    assert render_document(*subject, margin_mm=(25, 25, 25, 25), binding_mm=0,
                           two_sided=False, page_style="plain", page_numbering="arabic",
                           caption_alignment="normal", caption_size="small") == render_document(*subject)


def test_full_width_group_keeps_caption_and_note_scope(subject):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(0., 0., 1., 1.)),
              doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    normal = render_document(doc, restored, objectives, columns=2)
    tex = render_document(doc, restored, objectives, columns=2, full_width_blocks=(blocks[1].locator,))
    assert tex.index(r"\onecolumn") < tex.index(r"\begin{samepage}") < tex.index(r"\url{")
    assert tex.index(r"\url{") < tex.index(r"\includegraphics") < tex.index(r"\end{samepage}") < tex.index(r"\twocolumn")
    assert tex.index(r"\twocolumn") < tex.index("Folio de origen: 91")
    assert r"width=453.543307bp,height=\textheight" in tex
    assert tex.replace("\\onecolumn\n", "").replace("\\twocolumn\n", "").replace(
        "width=453.543307bp", "width=212.598425bp") == normal


@pytest.mark.parametrize("role", ["equation", "visual_body"])
@pytest.mark.parametrize("terminal", [False, True])
def test_full_width_independent_visual(subject, role, terminal):
    doc, restored, objectives = subject
    image = replace(block(2, role, literal="", asset="image.jpg"), bbox=(0., 0., 1., 1.))
    folio = replace(doc.evidence.blocks[4], locator="/pages/0/blocks/3", native_index=3)
    blocks = (*doc.evidence.blocks[:4], image) + (() if terminal else (folio,))
    actions = ("translate", "group", "translate", "preserve", "preserve") + (() if terminal else ("preserve",))
    doc = prepare(replace(doc.evidence, blocks=blocks), actions)
    tex = render_document(doc, restored, objectives, columns=2, full_width_blocks=(image.locator,))
    assert tex.index(r"\end{samepage}") < tex.index(r"\onecolumn") < tex.index("% source " + image.locator)
    assert r"width=453.543307bp,height=\textheight" in tex
    assert tex.count(r"\onecolumn") == 1
    assert tex.count(r"\twocolumn") == (0 if terminal else 1)
    assert tex.count("% source ") == len(blocks)
    assert tex.count(doc.evidence.assets[0].evidence.sha256 + ".jpg") == 2


def test_adjacent_full_width_roots_share_one_transition(subject):
    doc, restored, objectives = subject
    image = replace(block(2, "equation", literal="", asset="image.jpg"), bbox=(0., 0., 1., 1.))
    folio = replace(doc.evidence.blocks[4], locator="/pages/0/blocks/3", native_index=3)
    blocks = (*doc.evidence.blocks[:4], image, folio)
    doc = prepare(replace(doc.evidence, blocks=blocks),
                  ("translate", "group", "translate", "preserve", "preserve", "preserve"))
    selected = (blocks[1].locator, image.locator)
    tex = render_document(doc, restored, objectives, columns=2, full_width_blocks=selected)
    assert tex == render_document(doc, restored, objectives, columns=2, full_width_blocks=selected[::-1])
    assert tex.count(r"\onecolumn") == tex.count(r"\twocolumn") == 1
    assert tex.index(r"\onecolumn") < tex.index(r"\begin{samepage}") < tex.index(r"\end{samepage}")
    assert tex.index(r"\end{samepage}") < tex.index("% source " + image.locator) < tex.index(r"\twocolumn")
    assert r"width=\linewidth,height=.32\textheight,keepaspectratio" in tex


@pytest.mark.parametrize("selection,columns,reason", [
    (("/pages/0/blocks/99",), 2, "unsupported full-width block"),
    (("/pages/0/blocks/1/content/1",), 2, "unsupported full-width block"),
    (("/pages/0/blocks/0",), 2, "unsupported full-width block"),
    (("/pages/0/blocks/2",), 2, "unsupported full-width block"),
    (("/pages/0/blocks/1",) * 2, 2, "duplicate full-width selection"),
    (["/pages/0/blocks/1"], 2, "invalid full-width selection"),
    ((r"/pages/0/blocks/1\input{x}",), 2, "invalid full-width selection"),
    ((True,), 2, "invalid full-width selection"),
    (("/pages/0/blocks/1",), 1, "full-width selection requires two columns"),
])
def test_invalid_full_width_selection(subject, selection, columns, reason):
    with pytest.raises(ValueError, match=reason):
        render_document(*subject, columns=columns, full_width_blocks=cast(tuple[str, ...], selection))


def test_empty_full_width_selection_is_unchanged(subject):
    for columns in (1, 2):
        assert render_document(*subject, columns=columns) == render_document(
            *subject, columns=columns, full_width_blocks=())
