"""Composition contract; no compiler or scientific acceptance in these tests."""
from dataclasses import replace
from hashlib import sha256
from typing import cast
import re

import pytest

from core.chunking.document_preparation import BlockDecision, prepare_document
from core.chunking.protected_unit import RestoredSpan, RestoredUnit
from core.compiler.rendering.document_latex import Paper, Orientation, Navigation, render_document, _math, _url, _page_configuration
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
    assert r"\subsection*{\leavevmode\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}Título}" in tex
    assert r"50\% \$x\$ \textbackslash{}input " in tex
    assert r"\(" + FORMULA + r"\)\textsubscript{0}\url{" + URL + "}" in tex
    assert "assets/" + document.evidence.assets[0].evidence.sha256 + ".jpg" in tex
    assert tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}") < tex.index(r"\url{") < tex.index(r"\includegraphics") < tex.index(r"\end{sourcegroup}")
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
    r"x{", r"\left(x\right]", r"\right)", r"\begin{matrix}1\end{pmatrix}",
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
    assert r"{\small\itshape 50\%" in tex
    assert r"\url{" + URL + r"}\par}" in tex
    assert r"{\small Folio de origen: 91\par}" in tex
    assert r"\caption{" not in tex and r"\footnote{" not in tex
    assert tex == render_document(*subject)


@pytest.mark.parametrize("role,prefix,suffix", [
    ("footer", r"{\footnotesize\textit{Pie de origen: }", r"\par}"),
    ("aside", r"{\footnotesize\textit{Anotación lateral de origen: }", r"\par}"),
    ("footnote", r"{\footnotesize ", r"\par}"),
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
    assert tex.index("Título") < tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}")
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


@pytest.mark.parametrize("level", [None, 0, 7, True])
def test_heading_requires_observed_level(subject, level):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], reported_level=level), *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    with pytest.raises(ValueError, match="unsupported heading level"):
        render_document(doc, restored, objectives)


def test_blank_translated_heading_cannot_fall_back_to_source(subject):
    doc, restored, objectives = subject
    empty = replace(restored[0], spans=(RestoredSpan("text", " "),))
    with pytest.raises(ValueError, match="missing translated prose"):
        render_document(doc, (empty, restored[1]), objectives)


def test_plain_heading_navigation(subject):
    tex = render_document(*subject)
    assert r"\subsection*{\leavevmode\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}Título}" in tex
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


@pytest.mark.parametrize("role", ["footer", "aside", "footnote"])
def test_auxiliary_block_retains_position_and_small_type(subject, role):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], role=role, native_kind=role, reported_level=None), *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    environment = "sourcefooter" if role == "footer" else "sourceauxiliary"
    assert (tex.index(r"\begin{" + environment + "}") < tex.index("Título")
            < tex.index(r"\end{" + environment + "}") < tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}"))
    assert tex.count("Título") == 1 and r"\footnotesize" in tex
    assert r"\footnote{" not in tex
    if role == "footnote":
        assert "Nota de origen: " in tex


@pytest.mark.parametrize("folio_first", [True, False])
def test_footer_and_folio_share_one_bottom_insertion_in_native_order(subject, folio_first):
    doc, restored, objectives = subject
    first, group, caption, visual, folio = doc.evidence.blocks
    footer = replace(first, role="footer", native_kind="footer", reported_level=None)
    pair = (folio, footer) if folio_first else (footer, folio)
    tail = tuple(replace(b, locator=f"/pages/0/blocks/{i}", native_index=i)
                 for i, b in enumerate(pair, 2))
    evidence = replace(doc.evidence, blocks=(group, caption, visual, *tail))
    actions = ("preserve", "translate") if folio_first else ("translate", "preserve")
    doc = prepare(evidence, ("group", "translate", "preserve", *actions))
    units = doc.require_complete_units()
    rows = tuple(replace(r, unit_digest=u.digest) for r, u in zip(reversed(restored), units, strict=True))
    tex = render_document(doc, rows, objectives[::-1])
    assert r"\insert\footins" in tex and r"\skip\footins=10pt plus 2pt minus 2pt" in tex
    assert r"\skip\footins=10pt plus 1fill" not in tex and r"\vskip 0pt plus 1fill\tradSourceRule" in tex
    assert tex.count(r"\begin{sourcefooter}") == tex.count(r"\end{sourcefooter}") == 1
    before, tail_tex = tex.split(r"\begin{sourcefooter}")
    assert r"\end{sourcegroup}" in before
    body, after = tail_tex.split(r"\end{sourcefooter}")
    assert r"\end{document}" in after and r"\nobreak" in body
    assert body.count("Folio de origen: 91") == body.count("Pie de origen: }Título") == 1
    assert (body.index("Folio de origen") < body.index("Pie de origen")) == folio_first


def test_adjacent_source_pages_keep_distinct_footer_runs(subject):
    doc, restored, objectives = subject
    folio = doc.evidence.blocks[-1]
    second = replace(folio, locator="/pages/1/blocks/0", page_number=2, native_index=0,
                     spans=(span("/next", "text", "92"),))
    evidence = replace(doc.evidence, pages=(*doc.evidence.pages, ObservedPage(2, 600, 800)),
                       blocks=(*doc.evidence.blocks, second))
    doc = prepare(evidence, (*[b.decision.action for b in doc.blocks], "preserve"))
    tex = render_document(doc, restored, objectives)
    first, second_tex = tex.split(r"\begin{sourcefooter}")[1:]
    assert "Folio de origen: 91" in first and "Folio de origen: 92" in second_tex
    assert all(part.count(r"\end{sourcefooter}") == 1 for part in (first, second_tex))


def test_group_note_keeps_existing_association(subject):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:2], replace(doc.evidence.blocks[2], role="footnote", native_kind="footnote"), *doc.evidence.blocks[3:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    assert tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}") < tex.index(r"{\footnotesize 50\%") < tex.index(r"\includegraphics") < tex.index(r"\end{sourcegroup}")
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
    assert tex.index("% source /pages/0/blocks/0") < tex.index(visible) < tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}")
    assert r"\subsection*{\leavevmode\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}Título}" in render_document(*subject)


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
    assert r"\subsection*{\leavevmode\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}Título}" in tex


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
    ((2, 3, 4, 5, 6, 4), (0, 1, 2, 3, 4, 2)),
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
    if max(levels) > 3:
        assert "bookmarksdepth=5" in hierarchical
        hierarchical = hierarchical.replace(",bookmarksdepth=5", "")
    assert re.sub(r"\\pdfbookmark\[\d+\]", lambda _: r"\pdfbookmark[0]", hierarchical) == flat


def test_invalid_navigation_rejected(subject):
    with pytest.raises(ValueError, match="unsupported navigation"):
        render_document(*subject, navigation=cast(Navigation, "auto"))


@pytest.mark.parametrize("two_sided", [False, True])
def test_independent_margins_binding(subject, two_sided):
    doc, restored, objectives = subject
    blocks = (*doc.evidence.blocks[:3], replace(doc.evidence.blocks[3], bbox=(0., 0., 1., 1.)),
              doc.evidence.blocks[4])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, paper=(210, 300), margin_mm=(15, 25, 30, 35),
                          binding_mm=10, two_sided=two_sided)
    assert "left=15mm,right=25mm,top=30mm,bottom=35mm,bindingoffset=10mm" in tex
    assert tex.count(",twoside") == (2 if two_sided else 0)
    assert rf"\includegraphics[width={160 * 72 / 25.4:.6f}bp,height=\textheight,keepaspectratio]" in tex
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
    prefix = "{\\" + size + command + r"\itshape 50\%"
    assert prefix in tex
    assert tex.replace(prefix, r"{\small\itshape 50\%", 1) == default
    assert tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}") < tex.index(prefix) < tex.index(r"\end{sourcegroup}")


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
    ({"paper": (110, 200), "margin_mm": 20, "binding_mm": 1}, "insufficient page body"),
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



@pytest.mark.parametrize("kwargs", [{"columns": 1}, {"columns": 2}, {"column_gap_mm": 10},
                                    {"full_width_blocks": ()}])
def test_retired_output_column_options_rejected(subject, kwargs):
    with pytest.raises(TypeError, match="unexpected keyword argument"):
        render_document(*subject, **kwargs)


def test_measured_group_is_emitted_once_with_oversize_diagnostic(subject):
    tex = render_document(*subject)
    assert r"\setbox\sourcegroupbox=\vbox\bgroup\hsize=\linewidth" in tex
    assert r"\ifdim\dimexpr\ht\sourcegroupbox+\dp\sourcegroupbox\relax>\textheight" in tex
    assert r"\PackageWarningNoLine{sourcegroup}{Group \sourcegrouplocator\space exceeds page body; allowing breaks}" in tex
    assert r"\unvbox\sourcegroupbox" in tex
    assert r"\penalty0\box\sourcegroupbox" in tex
    assert tex.count(r"\begin{sourcegroup}{/pages/0/blocks/1}") == tex.count(r"\end{sourcegroup}") == 1
    assert tex.count(r"\includegraphics") == 1
    assert tex.count(FORMULA) == 1
    assert tex.count(r"\url{" + URL + "}") == 1
    assert all(token not in tex for token in (r"\onecolumn", r"\twocolumn", "twocolumn]", r"\columnsep"))


@pytest.mark.parametrize("level,command", [(1, "section"), (2, "subsection"), (3, "subsubsection")])
def test_heading_bookmark_is_inside_visible_heading(subject, level, command):
    doc, restored, objectives = subject
    blocks = (replace(doc.evidence.blocks[0], reported_level=level), *doc.evidence.blocks[1:])
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives)
    assert ("\\" + command + r"*{\leavevmode\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}Título}") in tex
    assert tex.count(r"\pdfbookmark[") == 1


def test_observed_preparation_to_composition(subject):
    """Synthetic responses only; no historical effects, tokenizer or compilation."""
    from apps.lab.r5_t2_preparation import prepare_document_objectives
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import restore_objective

    previous, _, _ = subject
    document = prepare_observed_document(
        previous.evidence, scientific_problems=previous.scientific_problems)
    objectives = prepare_document_objectives(document)
    old_objectives = prepare_document_objectives(previous)
    assert len(objectives) == len(old_objectives) == 2
    assert document.reference_sha256 != previous.reference_sha256
    assert tuple(o.user_message for o in objectives) == tuple(
        o.user_message for o in old_objectives)
    assert all(a.digest != b.digest and a.unit.digest != b.unit.digest
               for a, b in zip(objectives, old_objectives, strict=True))
    responses = ("Título sintético", "Leyenda sintética {v0}{v1} {v2}")
    with pytest.raises(ValueError, match="objective identity"):
        restore_objective(objectives[0], responses[0], old_objectives[0].digest)
    restored = tuple(restore_objective(o, response, o.digest)
                     for o, response in zip(objectives, responses, strict=True))
    assert all(u.scientific_admission == "NOT_EVALUATED" for u in restored)
    assert [(s.kind, s.text, s.locator, s.occurrence) for s in restored[1].spans
            if s.kind != "text"] == [
        ("math", FORMULA, "/m", 0), ("subscript", "0", "/s", 1),
        ("link", URL, "/l", 2)]
    digests = tuple(o.digest for o in objectives)
    tex = render_document(document, restored, digests)
    assert tex == render_document(document, restored, digests)
    assert [line.removeprefix("% source ") for line in tex.splitlines()
            if line.startswith("% source ")] == [b.locator for b in document.evidence.blocks]
    assert "Título sintético" in tex and "Leyenda sintética" in tex
    assert r"\(" + FORMULA + r"\)\textsubscript{0} \url{" + URL + "}" in tex
    asset = "assets/" + document.evidence.assets[0].evidence.sha256 + ".jpg"
    assert tex.count(asset) == 1
    assert tex.index(r"\begin{sourcegroup}{/pages/0/blocks/1}") < tex.index(
        "Leyenda sintética") < tex.index(asset) < tex.index(r"\end{sourcegroup}")
    assert "Folio de origen: 91" in tex
    assert document.evidence is previous.evidence
    assert document.scientific_problems == ("source finding",)


def test_listing_uses_visual_asset_only(subject):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document

    evidence = subject[0].evidence
    png = blob(b"\x89PNG\r\n\x1a\nfixture\0\0\0\0IEND\xaeB\x60\x82")
    listing = replace(block(3, "code", asset="code/1.png"), bbox=(.1, .1, .6, .2))
    evidence = replace(evidence, blocks=(evidence.blocks[0], listing),
                       assets=(DerivedAsset("code/1.png", png),))
    doc = prepare_observed_document(evidence)
    unit, = doc.require_complete_units()
    assert doc.blocks[1].decision.action == "preserve" and doc.blocks[1].unit is None
    assert len(doc.scientific_problems) == 1
    assert decode_document(*encode_document(doc)) == doc
    restored = RestoredUnit(unit.digest, PIN, (RestoredSpan("text", "Título"),))
    tex = render_document(doc, (restored,), (PIN,))
    assert tex.count("assets/" + png.sha256 + ".png") == 1
    assert "Código extraído" not in tex
    for bad in (replace(listing, literal="print(1)"), replace(listing, bbox=None)):
        with pytest.raises(ValueError, match="unsupported preserve"):
            prepare_observed_document(replace(evidence, blocks=(evidence.blocks[0], bad)))


def test_isolated_variables_from_snapshot_to_tex(subject):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    original = "For α and α, compare Δ with "
    paragraph = block(0, "text", spans=(span("/p", "text", original), span("/m", "math", r"\theta")))
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=(paragraph,), assets=()))
    assert decode_document(*encode_document(doc)) == doc
    unit, = doc.require_complete_units()
    assert "".join(p.raw for p in unit.pieces) == original + r"\theta"
    assert [(p.selection.start, p.selection.end) for p in unit.pieces if p.kind == "math"] == [
        (4, 5), (10, 11), (21, 22), (0, 6)]
    obj = prepare_objective(unit)
    assert "For {v0} and {v1}, compare {v2} with {v3}" in obj.user_message
    reply = "Para {v0} y {v1}, comparar {v2} con {v3}"
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert r"Para \tradSymbol{03b1}{\(\alpha\)} y \tradSymbol{03b1}{\(\alpha\)}, comparar \tradSymbol{0394}{\(\Delta\)} con \(\theta\)" in tex
    for bad in ("β", "", "{v1}", "{v0}{v0}", "{v0} β"):
        with pytest.raises(ValueError):
            restore_objective(obj, reply.replace("{v0}", bad), obj.digest)


def test_variable_boundaries_and_rendering(subject):
    from core.chunking.protected_unit import GREEK_VARIABLES
    from core.compiler.rendering.document_latex import _GREEK

    assert set(_GREEK) == set(GREEK_VARIABLES)
    for symbol in GREEK_VARIABLES:
        assert re.fullmatch(r"\\\(\\[a-zA-Z]+\\\)", _math(symbol))
    with pytest.raises(ValueError):
        _math("α" + r"\input{x}")
    paragraph = block(0, "text", spans=(
        span("/1", "text", "Aβ β2 α\u0301 Δx β-block µm U Ελληνι"),
        span("/2", "text", "κ"), span("/3", "text", "ά (λ).")))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [p.raw for p in unit.pieces if p.kind == "math"] == ["λ"]


def test_variable_continuation_offsets(subject):
    from infra.adapters.index_translate_unit import prepare_objective

    first = block(0, "text", spans=(span("/a", "text", "Use α"),))
    second = replace(block(1, "text", spans=(span("/b", "text", "and β."),)),
                     page_number=2, reported_continuation=True)
    evidence = replace(subject[0].evidence, blocks=(first, second), assets=(),
                       pages=(ObservedPage(1, 600, 800), ObservedPage(2, 600, 800)))
    unit, = prepare(evidence, ("translate", "continue")).require_complete_units()
    assert "Use {v0} and {v1}." in prepare_objective(unit).user_message


def test_math_symbols_across_prose_and_typed_formula(subject):
    from core.chunking.protected_unit import ISOLATED_VARIABLE
    from core.compiler.rendering.document_latex import _SYMBOLS, validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    assert all(ISOLATED_VARIABLE.fullmatch(c) for c in _SYMBOLS)
    for char, name in _SYMBOLS.items():
        assert _math(char) == r"\(" + ("-" if char == "−" else "\\" + name) + r"\)"
    paragraph = block(0, "text", spans=(span("/p", "text", "If α≤β, use "),
                                        span("/m", "math", "γx_1≠δ−2")))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    assert "If {v0}, use {v1}" in obj.user_message
    reply = "Si {v0}, usar {v1}"
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert r"Si \(\alpha\leq\beta\), usar \(\gamma x_1\neq\delta-2\)" in tex
    for replacement in ("", "≥", "{v1}≤", "{v2}", "{v1}{v1}"):
        with pytest.raises(ValueError):
            restore_objective(obj, reply.replace("{v1}", replacement), obj.digest)


@pytest.mark.parametrize("formula", [r"\α", r"β\input{a}", "x≤☃", r"\left(α\right]",
                                     r"\mathbb", r"\begin{bmatrix}1&2&3&4&5&6&7&8&9&0&1\end{bmatrix}"])
def test_unsupported_fragment_fails_without_translation(subject, formula):
    from core.compiler.rendering.document_latex import validate_render_inputs

    paragraph = block(0, "text", spans=(span("/p", "text", "Given "), span("/m", "math", formula)))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    with pytest.raises(ValueError):
        validate_render_inputs(doc, 400)

def test_page_regression_blocks_layout_before_translation(subject):
    from core.compiler.rendering.document_latex import validate_render_inputs

    doc = subject[0]
    blocks = (replace(doc.evidence.blocks[0], page_number=2), *doc.evidence.blocks[1:])
    evidence = replace(doc.evidence, blocks=blocks, pages=(*doc.evidence.pages, ObservedPage(2, 600, 800)))
    with pytest.raises(ValueError, match="page order"):
        validate_render_inputs(replace(doc, evidence=evidence), 400)


def test_extended_math_preservation_and_admission(subject):
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    raw = "Given ∀ℝ⊗𝑥 and ∀."
    paragraph = block(0, "text", spans=(span("/s", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    assert [(p.raw, p.selection.start) for p in unit.pieces if p.kind == "math"] == [
        ("∀", 6), ("ℝ", 7), ("⊗", 8), ("𝑥", 9), ("∀", 15)]
    obj = prepare_objective(unit)
    assert "Given {v0}{v1}{v2}{v3} and {v4}." in obj.user_message
    reply = "Dados {v0}{v1}{v2}{v3} y {v4}."
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert r"Dados \tradSymbol{2200}{\(\forall\)}\tradSymbol{211d}{\(\mathbb{R}\)}\tradSymbol{2297}{\(\otimes\)}\tradSymbol{d835dc65}{\(\mathit{x}\)} y \tradSymbol{2200}{\(\forall\)}." in tex
    with pytest.raises(ValueError):
        restore_objective(obj, reply + "ℝ", obj.digest)
    for value in ("𝕒", "⨊", "𝒶"):
        bad = block(0, "text", spans=(span("/s", "text", "Given " + value),))
        doc = prepare(replace(subject[0].evidence, blocks=(bad,), assets=()), ("translate",))
        with pytest.raises(ValueError, match="unsupported mathematical"):
            validate_render_inputs(doc, 400)


def test_extended_math_is_not_raw_tex():
    assert _math("∀x∈ℝ") == r"\(\forall x\in\mathbb{R}\)"
    assert _math("𝑨𝓐𝕬") == r"\(\tradBI{A}\tradBC{A}\tradBF{A}\)"
    assert _math("𝛼𝜶") == r"\({\alpha}\boldsymbol{\alpha}\)"
    assert _math(r"\forall") == _math("∀")
    for value in (r"\unknownsymbol", r"\tradBI{x}", r"\ℝ", r"𝑥\input{file}"):
        with pytest.raises(ValueError):
            _math(value)


def test_isolated_math_catalog_preserves_source_unicode():
    from core.chunking.protected_unit import ISOLATED_VARIABLE
    from core.compiler.rendering.document_latex import _fragment

    admitted = 0
    for code in range(0x1D800):
        char = chr(code)
        if not ISOLATED_VARIABLE.fullmatch(char):
            continue
        try:
            rendered = _fragment("math", char)
        except ValueError as exc:
            assert "unsupported mathematical" in str(exc)
            continue
        assert rendered.startswith(r"\tradSymbol{" + char.encode("utf-16-be").hex() + "}{")
        admitted += 1
    assert admitted == 1042
    with pytest.raises(ValueError):
        _math(r"\pdfliteral{EMC}")


def test_composite_prose_round_trip(subject):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective
    from core.compiler.rendering.document_latex import validate_render_inputs

    terms = ["x≤y", "α + β = γ", "x₁₂² + y²", "3.5 × 10⁻⁶", "βᵢ", "learning_rate",
             "25 kg/m²", "U_perp", "x≤y"]
    raw = "Compare " + ", ".join(terms) + "."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    from core.chunking.document_preparation import prepare_observed_document
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=(paragraph,), assets=()))
    assert decode_document(*encode_document(doc)) == doc
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    pieces = [p for p in unit.pieces if p.kind != "text"]
    assert [p.raw for p in pieces] == terms
    assert all(raw[p.selection.start:p.selection.end] == p.raw for p in pieces)
    obj = prepare_objective(unit)
    markers = ", ".join("{v%d}" % i for i in range(len(terms)))
    assert "Compare " + markers + "." in obj.user_message
    reply = "Comparar " + markers + "."
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.count(r"\(x\leq y\)") == 2
    assert r"\(x_{12}^{2} + y^{2}\)" in tex and r"\(3.5 \times 10^{-6}\)" in tex
    assert r"\(\beta_{i}\)" in tex and r"learning\_rate" in tex and r"U\_perp" in tex
    assert r"25 kg/m\({}^{2}\)" in tex
    for bad in ("z≤w", "{v1}", "{v0}{v0}", "{v0} z≤w", "{v0} rate_new"):
        with pytest.raises(ValueError):
            restore_objective(obj, reply.replace("{v0}", bad), obj.digest)


def test_prose_does_not_infer_words_or_rewrite_identifiers(subject):
    raw = "A model for a state-of-the-art method, a variable x and 12 samples."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces] == [("text", raw)]


@pytest.mark.parametrize("formula", [r"\frac{x}{\sqrt[3]{y}}", r"\dfrac{\hat{x}}{\vec{y}}",
    r"\overset{a}{\underset{b}{x}}", r"\sin^{2}(x)", r"x_{i}^{\frac{1}{2}}"])
def test_structured_commands(formula):
    assert _math(formula) == r"\(" + formula + r"\)"


@pytest.mark.parametrize("formula", [r"\frac{x}", r"\frac{}{x}", r"\sqrt[]{}", r"\sqrt[3{x}",
    r"\sqrt{\input{x}}", r"\vec", r"x^{\frac{1}}", "²", "x₁²₃", "x^2²", "x_", "x_{}",
    r"\frac{\write18{x}}{y}", r"\sqrt[\input{x}]{y}", r"\mathcal{a}"])
def test_reject_bad_arguments_and_scripts(formula):
    with pytest.raises(ValueError):
        _math(formula)


def test_expression_crossing_native_locators_is_not_partially_translated(subject):
    paragraph = block(0, "text", spans=(span("/a", "text", "Given x"), span("/b", "text", "≤y.")))
    with pytest.raises(ValueError, match="across spans"):
        prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))


def test_untyped_script_and_negative_operand():
    from core.chunking.protected_unit import PROTECTED_PROSE

    for value in ("x^12", "x^2 + y^2", "x - y = z", "x≤-3", "x₁²", "α + β = γ"):
        assert PROTECTED_PROSE.fullmatch(value)
    for value in ("x^word", "a+book", "αβ", "προ", "a-model"):
        assert not PROTECTED_PROSE.search(value)


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "range", "asset"])
def test_pretranslation_requires_exact_preparation(subject, mutation):
    from core.compiler.rendering.document_latex import validate_render_inputs

    doc = subject[0]
    validate_render_inputs(doc, 400)
    first, group, caption, visual, folio = doc.blocks
    unit = caption.unit
    if mutation == "missing":
        caption = replace(caption, unit=None)
    elif mutation == "duplicate":
        caption = replace(caption, unit=first.unit)
    elif mutation == "range":
        caption = replace(caption, unit=replace(unit, pieces=unit.pieces[1:]))
    else:
        extra = replace(doc.evidence.assets[0], path="unused.jpg")
        doc = replace(doc, evidence=replace(doc.evidence, assets=(*doc.evidence.assets, extra)))
    with pytest.raises(ValueError, match="prepared document differs|asset coverage"):
        validate_render_inputs(replace(doc, blocks=(first, group, caption, visual, folio)), 400)


def test_distinct_occurrences_can_share_visual_bytes(subject):
    from core.compiler.rendering.document_latex import validate_render_inputs

    doc, restored, objectives = subject
    original = doc.evidence.blocks[3]
    equation = replace(original, locator="/pages/0/blocks/3", role="equation",
                       parent=None, native_kind="equation", native_index=3)
    evidence = replace(doc.evidence, blocks=(*doc.evidence.blocks, equation))
    doc = prepare(evidence, ("translate", "group", "translate", "preserve", "preserve", "preserve"))
    validate_render_inputs(doc, 400)
    tex = render_document(doc, restored, objectives)
    assert tex.count(evidence.assets[0].evidence.sha256 + ".jpg") == 2
    assert [line for line in tex.splitlines() if line.startswith("% source ")] == [
        "% source " + block.locator for block in evidence.blocks]


@pytest.mark.parametrize("role", ["caption", "visual_body"])
def test_visual_member_requires_real_owner_and_matching_locator(subject, role):
    from core.compiler.rendering.document_latex import validate_render_inputs

    doc = subject[0]
    actions = tuple(b.decision.action for b in doc.blocks)
    for parent, locator in [(None, "/pages/0/blocks/8"),
                            ("/pages/0/blocks/1", "/pages/0/blocks/8/content/0")]:
        blocks = tuple(replace(b, parent=parent, locator=locator) if b.role == role else b
                       for b in doc.evidence.blocks)
        with pytest.raises(ValueError, match="visual parent|unsupported group children"):
            validate_render_inputs(prepare(replace(doc.evidence, blocks=blocks), actions), 400)


def test_visual_references_survive_translation_and_replay(subject):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    _, group, caption, body, _ = subject[0].evidence.blocks
    caption = replace(caption, spans=(span("/a", "text", "Figure "),
        span("/b", "text", "4.2(a). Compare Table S7 and Figs. 2–4 with x≤y.")))
    evidence = replace(subject[0].evidence, blocks=(group, caption, body))
    doc = prepare_observed_document(evidence)
    assert not doc.scientific_problems and decode_document(*encode_document(doc)) == doc
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces if p.kind != "text"] == [
        ("literal", "4.2(a)"), ("literal", "S7"), ("literal", "2–4"), ("math", "x≤y")]
    assert unit.pieces[1].selection.locator == "/b" and unit.pieces[1].selection.start == 0
    obj = prepare_objective(unit)
    reply = "Figura {v0}. Comparar la tabla {v1} y las figuras {v2} con {v3}."
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.index(r"\begin{sourcegroup}") < tex.index("Figura 4.2(a)") < tex.index(r"\end{sourcegroup}")
    for bad in ("Tabla {v0}", "Figura 9 {v0}", "Figura {v0}2", "Figura {v1}", "{v0}"):
        with pytest.raises(ValueError):
            restore_objective(obj, reply.replace("Figura {v0}", bad), obj.digest)
    forged = replace(restored, spans=(RestoredSpan("text", "Tabla "), *restored.spans[1:]))
    with pytest.raises(ValueError, match="visual reference mismatch"):
        render_document(doc, (forged,), (obj.digest,))


def test_competing_claims_warn_without_reparenting_or_duplicating(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import decode_document, encode_document

    _, group, caption, body, _ = subject[0].evidence.blocks
    caption = replace(caption, spans=(span("/a", "text", "Fig. 7. Shared caption"),))
    other = block(2, "figure")
    second = block(0, "caption", parent=other.locator, spans=(span("/b", "text", "Figure 7. Next"),))
    visual = block(1, "visual_body", parent=other.locator, literal="", asset=body.asset_path)
    for labels, expected in [((second,), 2), ((), 0)]:
        blocks = (group, caption, body, other, *labels, visual)
        doc = prepare_observed_document(replace(subject[0].evidence, blocks=blocks))
        assert doc.evidence.blocks == blocks and len(doc.scientific_problems) == expected
        assert decode_document(*encode_document(doc)) == doc
        assert all("compartido" in w and "Shared" not in w for w in doc.scientific_problems)


@pytest.mark.parametrize("text,warning", [
    ("Table 3. Measurements", "conflicto"), ("2.4.1 Sample", "título"),
    ("(a) Setting", None), ("Panels A and B", None), ("See Table 7.", None)])
def test_caption_signals_are_not_assignment_rules(subject, text, warning):
    from core.chunking.document_preparation import prepare_observed_document

    _, group, caption, body, _ = subject[0].evidence.blocks
    caption = replace(caption, spans=(span("/a", "text", text),))
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=(group, caption, body)))
    assert doc.evidence.blocks[1] == caption
    if warning:
        assert warning in doc.scientific_problems[0] and caption.locator in doc.scientific_problems[0]
    else:
        assert not doc.scientific_problems


def test_joint_labels_and_detached_prose_are_advisory(subject):
    from core.chunking.document_preparation import prepare_observed_document

    _, group, caption, body, _ = subject[0].evidence.blocks
    first = replace(caption, spans=(span("/a", "text", "Fig. 2. Detail"),))
    second = block(2, "caption", parent=group.locator, spans=(span("/b", "text", "Figure 3. Other"),))
    detached = block(2, "text", spans=(span("/c", "text", "Table 4: Results"),))
    evidence = replace(subject[0].evidence, blocks=(group, first, body, second, detached))
    doc = prepare_observed_document(evidence)
    assert len(doc.scientific_problems) == 2 and doc.evidence == evidence
    assert any(group.locator in w for w in doc.scientific_problems)
    assert any(detached.locator in w for w in doc.scientific_problems)


def test_reference_boundaries_preserve_math_and_ambiguous_spans(subject):
    p = block(0, "text", spans=(span("/a", "text", "Figure 2 + 3 and Table 25 kg."),))
    evidence = replace(subject[0].evidence, blocks=(p,), assets=())
    unit, = prepare(evidence, ("translate",)).require_complete_units()
    assert [(x.kind, x.raw) for x in unit.pieces if x.kind != "text"] == [
        ("math", "2 + 3"), ("literal", "25 kg")]
    split = replace(p, spans=(span("/a", "text", "Figure 2."), span("/b", "text", "4. Caption")))
    with pytest.raises(ValueError, match="across spans"):
        prepare(replace(evidence, blocks=(split,)), ("translate",))


@pytest.mark.parametrize("order", [(0, 4, 1, 2, 3), (0, 1, 3, 2, 4)])
def test_layout_rejects_joint_reordering_of_blocks_and_decisions(subject, order):
    from core.compiler.rendering.document_latex import validate_render_inputs

    doc, restored, objectives = subject
    ev = replace(doc.evidence, blocks=tuple(doc.evidence.blocks[i] for i in order))
    changed = prepare(ev, tuple(doc.blocks[i].decision.action for i in order))
    with pytest.raises(ValueError, match="block order"):
        validate_render_inputs(changed, 400)
    with pytest.raises(ValueError, match="block order"):
        render_document(changed, restored, objectives)


def test_column_transition_keeps_numeric_source_order_across_empty_page(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    blocks = tuple(replace(block(i, "text", spans=(span(f"/s{i}", "text", f"Part {i}."),)),
                           bbox=box, page_number=page, locator=f"/pages/{page - 1}/blocks/{i}")
                   for i, page, box in [(9, 1, (0.1, 0.8, 0.4, 0.9)),
                                        (10, 1, (0.6, 0.1, 0.9, 0.2)),
                                        (0, 3, (0.1, 0.1, 0.4, 0.2))])
    ev = replace(subject[0].evidence, blocks=blocks, assets=(),
                 pages=tuple(ObservedPage(n, 600, 800) for n in range(1, 4)))
    doc = prepare_observed_document(ev)
    objectives = tuple(prepare_objective(u) for u in doc.require_complete_units())
    assert all(o.user_message.endswith(f"Part {i}.") for o, i in zip(objectives, (9, 10, 0), strict=True))
    restored = tuple(restore_objective(o, reply, o.digest) for o, reply in zip(
        objectives, ("Izquierda.", "Derecha.", "Final."), strict=True))
    pins = tuple(o.digest for o in objectives)
    tex = render_document(doc, restored, pins)
    assert tex.index("Izquierda.") < tex.index("Derecha.") < tex.index("Final.")
    with pytest.raises(ValueError, match="identity"):
        render_document(doc, restored[::-1], pins[::-1])


@pytest.mark.parametrize("command", [r"\mathbb", r"\mathrm", r"\boldsymbol", r"\pmb"])
def test_math_argument_must_exist_within_its_group_or_cell(command):
    for value in (command, "{" + command + "}", command + "{}",
                  r"\begin{bmatrix}" + command + r"&1\end{bmatrix}"):
        with pytest.raises(ValueError, match="math argument"):
            _math(value)
    for arg in (" R", "{R}"):
        assert _math(command + arg) == r"\(" + command + arg + r"\)"


def test_matrix_matches_amsmath_column_limit():
    row = "&".join("1234567890")
    formula = r"\begin{bmatrix}" + row + r"\\" + row + r"\end{bmatrix}"
    assert _math(formula) == r"\(" + formula + r"\)"
    with pytest.raises(ValueError, match="matrix column"):
        _math(formula.replace(row, row + "&0"))


def test_compound_boundaries_from_prose_to_rendering(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    raw = "Compare x≤y^10 and x≤y/z in Figure 3.2 with 10 kg and sample_id. Repeat x≤y^10."
    paragraph = block(0, "text", spans=(span("/p", "text", raw), span("/m", "math", "x^10")))
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=(paragraph,), assets=()))
    assert decode_document(*encode_document(doc)) == doc
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    pieces = [p for p in unit.pieces if p.kind != "text"]
    assert [p.raw for p in pieces] == ["x≤y^10", "x≤y/z", "3.2", "10 kg", "sample_id", "x≤y^10", "x^10"]
    assert all(raw[p.selection.start:p.selection.end] == p.raw for p in pieces[:-1])
    obj = prepare_objective(unit)
    assert "Compare {v0} and {v1} in Figure {v2} with {v3} and {v4}. Repeat {v5}.{v6}" in obj.user_message
    reply = "Comparar {v0} y {v1} en la Figura {v2} con {v3} y {v4}. Repetir {v5}.{v6}"
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.count(r"\(x\leq y^{10}\)") == 2
    assert r"\(x\leq y/z\)" in tex and r"\(x^10\)" in tex


@pytest.mark.parametrize("value", [
    "x≤y^word", "x≤y^10.5", "x≤y//z", "x≤y/(z+1", "x≤y^2^3", "x≤y_1__2", "x≤y∗z",
    "(a+b)^", "x≤y^10z", "x≤y^", "x≤y/z +", "α+β /", "x≤y(z", "x≤y * z", "x ≤ y_1_",
])
def test_reject_partial_mathematics_before_inference(subject, value):
    paragraph = block(0, "text", spans=(span("/p", "text", f"Compare {value} today."),))
    with pytest.raises(ValueError, match="ambiguous"):
        prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))


def test_bare_slashes_stay_in_prose(subject):
    raw = "In A/B testing (A/B), use a 2/3 majority for the X/Y protocol."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces] == [("text", raw)]


@pytest.mark.parametrize(("formula", "expected"), [
    ("βY", r"\beta Y"), ("βy + α", r"\beta y + \alpha"), ("γX + δZ", r"\gamma X + \delta Z"),
    ("2αβx", r"2\alpha\beta x"), ("α+β x", r"\alpha+\beta x"), ("σ²X", r"\sigma^{2}X"),
    ("β₁X₁ + β₂X₂", r"\beta_{1}X_{1} + \beta_{2}X_{2}"),
    ("T_i^k", "T_i^k"), ("T_ij^k", "T_{ij}^k"), ("T_i_j = 0", "T_i{}_j = 0"),
    ("T_i_j^k", "T_i{}_j{}^k"), ("T_i_j^k+n", "T_i{}_j{}^k+n"),
    ("T_i_j^k + αβ", r"T_i{}_j{}^k + \alpha\beta"),
    ("x≤y_1_2", r"x\leq y_1{}_2"), ("T_12_34^10", "T_{12}{}_{34}{}^{10}"),
    ("x≤y/(z+1)", r"x\leq y/(z+1)"), ("x≤y_1", r"x\leq y_1"), ("x ≤ y_1", r"x \leq y_1"),
    ("(a+b)^n", "(a+b)^n"), ("x≤y(z)", r"x\leq y(z)"),
    ("f(g(x))", "f(g(x))"), ("log(p/(1-p))", r"\log(p/(1-p))"),
    ("[a,b;c,d]", r"\begin{bmatrix}a&b\\c&d\end{bmatrix}"),
    ("det([a,b;c,d])", r"\det(\begin{bmatrix}a&b\\c&d\end{bmatrix})"),
    ("sqrt(x^2+y^2)", r"\sqrt{x^2+y^2}"),
    ("∑_(i=1)^n x_i", r"\sum_{(i=1)}^n x_i"),
    ("(X^T X)^(-1)X^T y", "(X^T X)^{(-1)}X^T y"),
    ("∫_0^1 f(x) dx", r"\int_0^1 f(x) dx"),
    ("h(x)=sin(f(x))+cos(x)", r"h(x)=\sin(f(x))+\cos(x)"),
])
def test_structured_prose_round_trip(subject, formula, expected):
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    raw = f"We compare {formula} (see Figure 2) with the estimate."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    assert [p.raw for p in unit.pieces if p.kind != "text"] == [formula, "2"]
    obj = prepare_objective(unit)
    assert "We compare {v0} (see Figure {v1}) with the estimate." in obj.user_message
    reply = "Comparamos {v0} (ver Figura {v1}) con la estimación."
    restored = restore_objective(obj, reply, obj.digest)
    assert r"\(" + expected + r"\)" in render_document(doc, (restored,), (obj.digest,))
    with pytest.raises(ValueError, match="unexpected unprotected"):
        restore_objective(obj, reply + " f(g(x))", obj.digest)


@pytest.mark.parametrize("formula", ["T_i__j^k", "T" + "_i" * 33 + "^k", "[a,b;c]", "sqrt(x", "x" + "^2" * 1000,
                                     "(" * 70 + "x+1" + ")" * 70])
def test_invalid_structured_candidate_never_falls_back_to_prefix(subject, formula):
    paragraph = block(0, "text", spans=(span("/p", "text", f"Compare {formula} today."),))
    with pytest.raises(ValueError, match="ambiguous"):
        prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))


def test_product_boundaries_and_offsets_in_prose(subject):
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    raw = "Given βY , where β is a coefficient, compare α + β x, f(x, y) and T_i_j^k+n."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    pieces = [p for p in unit.pieces if p.kind == "math"]
    assert [p.raw for p in pieces] == ["βY", "β", "α + β x", "f(x, y)", "T_i_j^k+n"]
    assert all(raw[p.selection.start:p.selection.end] == p.raw for p in pieces)
    obj = prepare_objective(unit)
    assert "Given {v0} , where {v1} is a coefficient, compare {v2}, {v3} and {v4}." in obj.user_message
    with pytest.raises(ValueError, match="unexpected unprotected"):
        restore_objective(obj, "Dados {v0} {v1} {v2} {v3} {v4} y βZ.", obj.digest)


def test_products_do_not_consume_prose_or_identifiers(subject):
    raw = "Call β a coefficient. Compare β-blockers, Straße, sample_id and U_perp."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces if p.kind != "text"] == [
        ("math", "β"), ("literal", "sample_id"), ("literal", "U_perp")]


@pytest.mark.parametrize("name", ["a_b_c", "T_i_j", "field_a_b", "x_1_2"])
def test_bare_identifier_stays_literal(subject, name):
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    raw = f"Use {name} as a field name ({name}, x_y_z)."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces if p.kind != "text"] == [("literal", name)] * 2 + [("literal", "x_y_z")]
    obj = prepare_objective(unit)
    restored = restore_objective(obj, "Usá {v0} como nombre de campo ({v1}, {v2}).", obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.count(name.replace("_", r"\_")) == 2


@pytest.mark.parametrize("formula", ["T_{ij}^k", "T_{i_j}^k", "T_i{}_j{}^k", "T _ { i _ { j } } ^ { k }"])
def test_explicit_math_indices_preserve_grouping(subject, formula):
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    paragraph = block(0, "text", spans=(span("/p", "text", "Compare "), span("/m", "math", formula)))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    assert "Compare {v0}" in obj.user_message
    restored = restore_objective(obj, "Compará {v0}", obj.digest)
    assert r"\(" + formula + r"\)" in render_document(doc, (restored,), (obj.digest,))


def test_native_double_subscript_never_uses_prose_convention(subject):
    from core.compiler.rendering.document_latex import validate_render_inputs

    paragraph = block(0, "text", spans=(span("/p", "text", "Compare "), span("/m", "math", "T_i_j^k")))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    with pytest.raises(ValueError, match="invalid math script"):
        validate_render_inputs(doc, 400)


@pytest.mark.parametrize("level,command", [
    (1, r"\chapter*"), (2, r"\section*"), (3, r"\subsection*"),
    (4, r"\subsubsection*"), (5, r"\bfseries\itshape"), (6, r"\itshape"),
])
def test_book_heading_preserves_level_and_content(subject, level, command):
    doc, restored, objectives = subject
    first, *tail = doc.evidence.blocks
    blocks = (replace(first, reported_level=level), *tail)
    doc = prepare(replace(doc.evidence, blocks=blocks), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, document_class="book", page_style="empty")
    assert r"\documentclass[11pt,a4paper,oneside,openany]{book}" in tex
    prefix = command + "{" if level <= 4 else "{" + command + " "
    assert prefix + r"\leavevmode\pdfbookmark[0]{Título}{r5.heading.pages.0.blocks.0}Título" in tex
    assert tex.count(r"\chapter*") == tex.count(r"\thispagestyle{empty}") == int(level == 1)
    assert tex.count(r"\includegraphics") == tex.count("Folio de origen: 91") == 1
    assert r"{\small\itshape 50\%" in tex


def test_book_title_and_article_default(subject):
    assert render_document(*subject) == render_document(*subject, document_class="article")
    doc, restored, objectives = subject
    first, *tail = doc.evidence.blocks
    title = replace(first, role="document_title", native_kind="doc_title", reported_level=1)
    doc = prepare(replace(doc.evidence, blocks=(title, *tail)), tuple(b.decision.action for b in doc.blocks))
    tex = render_document(doc, restored, objectives, document_class="book", two_sided=True)
    assert r"\documentclass[11pt,a4paper,twoside,openany]{book}" in tex
    assert r"\chapter" not in tex and r"\LARGE\bfseries" in tex


@pytest.mark.parametrize("source, level, chapter", [
    ("Chapter 5: Machine Learning", 2, True),
    ("CHAPTER IX", 1, True),
    ("Capítulo 12 — Estimación", 2, True),
    ("Chapter 1. Introduction", 2, True),
    ("Regularization", 2, False),
    ("Ridge regression", 2, False),
    ("3.8.4 Estimation", 2, False),
    ("Chapter 5.2", 2, False),
    ("Chapter 5: Methods ..... 30", 2, False),
    ("Chapter 5 exercises", 2, False),
    ("Chapter 5: Methods", 3, False),
    ("Chapter IIII", 2, False),
])
def test_book_chapter_uses_only_printed_source_label(subject, source, level, chapter):
    doc, _, _ = subject
    role = "document_title" if level == 1 else "heading"
    title = block(0, role, level=level, spans=(span("/t", "text", source),))
    section = block(1, "heading", level=2, spans=(span("/s", "text", "Regularization"),))
    doc = prepare(replace(doc.evidence, blocks=(title, section), assets=()), ("translate", "translate"))
    objectives = ("b" * 64, "c" * 64)
    restored = tuple(RestoredUnit(unit.digest, pin, (RestoredSpan("text", text),))
                     for unit, pin, text in zip(doc.require_complete_units(), objectives,
                                                ("Título", "Capítulo 8: Error"), strict=True))
    article = render_document(doc, restored, objectives)
    book = render_document(doc, restored, objectives, document_class="book", navigation="hierarchical")
    assert r"\chapter*" not in article
    assert book.count(r"\chapter*") == int(chapter)
    assert book.count(r"\section*") == 1 + int(level == 2 and not chapter)
    assert r"\pdfbookmark[0]{Capítulo 8: Error}" in book
    assert title.reported_level == level


def test_book_running_chapter_footer_stays_in_footer(subject):
    doc, _, _ = subject
    footer = block(0, "footer", spans=(span("/f", "text", "Chapter 5: Machine Learning"),))
    doc = prepare(replace(doc.evidence, blocks=(footer,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    row = RestoredUnit(unit.digest, PIN, (RestoredSpan("text", "Capítulo 5: Aprendizaje"),))
    tex = render_document(doc, (row,), (PIN,), document_class="book")
    assert r"\chapter*" not in tex
    assert "Capítulo 5: Aprendizaje" in tex.split(r"\begin{sourcefooter}")[1].split(r"\end{sourcefooter}")[0]


def test_references_are_selectable_source_text_without_translation_or_link_targets(subject):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs

    evidence = subject[0].evidence
    heading = block(0, "heading", level=2, spans=(span("/h", "text", "References"),))
    entry = block(1, "reference", spans=(
        span("/a", "text", "[45] Smith & Pérez. ROUGE-1/2/L [45]. "),
        span("/b", "text", "Original title", target="https://example.org/hidden"),
        span("/c", "code", r" a_b 50% \input{bad}")))
    tail = replace(block(2, "reference", spans=(span("/d", "text", "FMLM+ [49]. "),
        span("/e", "math", "x^2"))), reported_continuation=True)
    evidence = replace(evidence, blocks=(heading, entry, tail), assets=())
    doc = prepare_observed_document(evidence)
    assert decode_document(*encode_document(doc)) == doc
    unit, = doc.require_complete_units()
    assert unit.block_locator == heading.locator
    validate_render_inputs(doc, 450)
    restored = RestoredUnit(unit.digest, PIN, (RestoredSpan("text", "Referencias"),))
    tex = render_document(doc, (restored,), (PIN,))
    assert tex.index("Referencias") < tex.index(r"[45] Smith \& Pérez") < tex.index("FMLM+ [49]")
    assert tex.count("Original title") == 1 and "example.org" not in tex
    assert r"a\_b 50\% \textbackslash{}input\{bad\}" in tex
    assert r"\includegraphics" not in tex and r"\input{bad}" not in tex
    with pytest.raises(ValueError, match="unsupported translate"):
        prepare(evidence, ("translate", "translate", "preserve"))
    for bad in ((), (span("/a", "text", " "),)):
        with pytest.raises(ValueError, match="unsupported preserve"):
            prepare_observed_document(replace(evidence, blocks=(heading, replace(entry, spans=bad))))
    for bad in (span("/a", "math", r"\input{bad}"), span("/a", "text", "bad\x00")):
        invalid = replace(evidence, blocks=(heading, replace(entry, spans=(bad,))))
        with pytest.raises(ValueError):
            validate_render_inputs(prepare_observed_document(invalid), 450)


@pytest.mark.parametrize(("name", "citation", "factor"), [
    ("ROUGE-1/2/L", "[45]", "11×"), ("FMLM+", "[49]", "5.8×"),
    ("QZTR-7/B+", "[128]", "3.75×"), ("XK-4.1", "[3, 15–19]", "42×"),
    ("S-FLM", "[50]", "16×"), ("C++", "[8-10]", "2×"),
])
def test_contextual_literals_from_capture_to_tex(subject, name, citation, factor):
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    raw = f"Compare {name} {citation} with {factor} fewer steps and x×3."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces if p.kind != "text"] == [
        ("literal", name), ("literal", citation), ("literal", factor), ("math", "x×3")]
    assert all(raw[p.selection.start:p.selection.end] == p.raw for p in unit.pieces)
    obj = prepare_objective(unit)
    reply = "Comparamos {v0} {v1} con {v2} menos pasos y {v3}."
    restored = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert f"{name} {citation} con {factor} menos pasos" in tex
    with pytest.raises(ValueError, match="protected occurrence"):
        restore_objective(obj, reply.replace("{v1}", "{v0}"), obj.digest)


@pytest.mark.parametrize("raw", [
    "A[45]", "x + [2]", "matrix [1, 2]", "range [1,2]", "X = [0,1]", "[1,2;3,4]",
    "x [45]", "A/B testing", "ABC+ x = y", "AI-based tools", "AB-2 = x", "x + XY-3 [12]",
    "11×3", "11×x", "2× sin(x)", "2× log x", "3×10^5", "x = 11× fewer", "x × 2× faster",
    "sin(x) [45]", "f(data) [12]", "(x + y) [12]", "See [45] + x", "See [12,]", "See [4]²", "See [12] [1,2;3,4]",
])
def test_context_does_not_claim_operands_or_malformed_citations(raw):
    from core.chunking.prose_math import contextual_literals

    assert not list(contextual_literals(raw))


def test_context_repeated_citations_and_multipliers(subject):
    raw = "See studies [3, 5–7] and Smith et al. [8]. We improved by 16×. See (Task7 English–French, En–Fr) [3, 5–7]."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.raw, p.occurrence) for p in unit.pieces if p.kind == "literal"] == [
        ("[3, 5–7]", 0), ("[8]", 1), ("16×", 2), ("[3, 5–7]", 3)]


@pytest.mark.parametrize("formula", ["11×3", "11×x", "2× sin(x)", "3×10^5", "[1,2;3,4]", "T_i_j = 0"])
def test_context_keeps_complete_math_between_literals(subject, formula):
    raw = f"Use QZ-7/B+ [12] to compute {formula} with 3× fewer steps."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    assert [(p.kind, p.raw) for p in unit.pieces if p.kind != "text"] == [
        ("literal", "QZ-7/B+"), ("literal", "[12]"), ("math", formula), ("literal", "3×")]


@pytest.mark.parametrize("value", ["ABC+ x = y", "X = [0,1]", "x + [2]", "2× log x"])
def test_context_preserves_ambiguous_math_rejection(subject, value):
    raw = f"See studies [4] and compute {value} today."
    paragraph = block(0, "text", spans=(span("/p", "text", raw),))
    with pytest.raises(ValueError, match="ambiguous"):
        prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))


def test_raw_symbol_inventory_is_reviewed_and_matches_unicode():
    from core.compiler.rendering.document_latex import _SYMBOL_COMMANDS, _SYMBOLS

    # A new renderer mapping must be reviewed before it gains raw input capability.
    inventory = " ".join(sorted(_SYMBOL_COMMANDS)).encode()
    assert sha256(inventory).hexdigest() == "c48979d4f7929c2e7543a0f6f67ae25e48604b43505da63a869103fc32f1652b"
    for char, name in _SYMBOLS.items():
        if name != "-":
            assert _math("\\" + name) == _math(char)


@pytest.mark.parametrize("name", ["matrix", "pmatrix", "bmatrix", "Bmatrix", "vmatrix", "Vmatrix"])
def test_math_matrix_family(name):
    for body in ("1", r"1 & \ell \\ \phi & \hat{x}"):
        formula = rf"\begin{{{name}}}{body}\end{{{name}}}"
        assert _math(formula) == r"\(" + formula + r"\)"


@pytest.mark.parametrize("formula", [
    r"\mathcal { V } = \{ e _ { 1 } , \ldots , e _ { K } \}",
    r"p_{\psi}(x^i\mid\hat{z}^{(k)})", r"\ell_1<\ell_2<\cdots<\ell_K",
    r"\begin{array} { r } { \hat { z } ^ { ( K ) } = \sum _ { k = 1 } ^ { K } e_k(r_k) }\end{array}",
    r"\begin{array}{l c r}a&b&c\\d&e&f\end{array}",
    r"\begin{cases}x^2&x\geq 0\\-x&x<0\end{cases}",
    r"\begin{aligned}x&=y\\z&=\frac{1}{2}\end{aligned}",
    r"\left\langle u,v\right\rangle \le \left\lVert u\right\rVert",
    r"\left\lceil\frac{n}{2}\right\rceil", r"\left\lfloor x\right\rfloor",
    r"\int_0^1 f^{\prime}(x)dx", r"\forall x\in\mathbb{R}", r"\prod_{j=1}^n x_j",
])
def test_native_math_from_preparation_through_restore_and_render(subject, formula):
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    paragraph = block(0, "text", spans=(span("/p", "text", "Given "), span("/m", "math", formula)))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    assert "Given {v0}" in obj.user_message and formula not in obj.user_message
    restored = restore_objective(obj, "Dado {v0}", obj.digest)
    assert restored.spans[-1].text == formula
    assert render_document(doc, (restored,), (obj.digest,)).count(r"\(" + formula + r"\)") == 1


@pytest.mark.parametrize("formula", [
    "~", " ~ ~ ", r"\mathrm{~}", r"\frac{~ ~}{x}", r"\frac{x}~{y}", r"\sqrt~[3]{x}",
    r"\pmb~x", "x^~2", "x~_i", "x_{~}", r"\left~(x\right)", r"\begin{matrix}x&~\end{matrix}",
    r"\~n", r"\input~{file}", r"\nobreak\ x", "x~^^41", r"\mathcal{A~B}",
    r"\begin{array}x\end{array}", r"\begin{array}{}x\end{array}",
    r"\begin{array}{c|c}x&y\end{array}", r"\begin{array}{cc}x\end{array}",
    r"\begin{array}{c}x&y\end{array}", r"\begin{array}{ccccccccccc}x\end{array}",
    r"\begin{array}{@{\input{x}}c}a\end{array}", r"\begin{array}{*{2}{c}}x&y\end{array}",
    r"\begin{array}{r}\begin{pmatrix}1\end{pmatrix}\end{array}",
    r"\begin{pmatrix}x&y\\z\end{pmatrix}", r"\begin{aligned}[t]x&=1\end{aligned}",
    r"\begin{aligned}x&=1&y\end{aligned}", r"\begin{cases}x\end{cases}",
    r"\begin{matrix}x\\[5pt]y\end{matrix}", r"\begin{matrix}x&\mathrm\end{matrix}",
    r"\begin{matrix}x&\frac{1}\end{matrix}", r"\begin{matrix}^2\end{matrix}",
    r"\begin{matrix}x\\\end{matrix}", r"\begin{matrix}{x&y}\end{matrix}",
    r"\begin{array}{r}\end{array}", r"\begin{document}x\end{document}",
    r"\begin{equation}x\end{equation}", r"\left\langle x\right\rceil",
    r"\sum_{\input{file}}", r"\phi\write18{abc}", r"\ell\def\x{y}",
    r"\csname input\endcsname", r"\usepackage{amsmath}", r"\begin {matrix}1\end {matrix}",
    r"\begin{matrix}\input{file}\end{matrix}", r"\begin{array}{c}\end{document}\end{array}",
    "{" * 65 + "x" + "}" * 65, "a" * 8193, r"\begin{matrix}" + r"x\\" * 64 + r"x\end{matrix}",
])
def test_native_math_keeps_structural_and_command_guards(formula):
    with pytest.raises(ValueError):
        _math(formula)


def test_math_tie_preserves_original_until_rendering(subject):
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    formula = r"x \mathrm { ~ - ~ } \Delta y"
    paragraph = block(0, "text", spans=(span("/p", "text", "Given "), span("/m", "math", formula)))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    assert "Given {v0}" in obj.user_message and formula not in obj.user_message
    restored = restore_objective(obj, "Dado {v0}", obj.digest)
    assert restored.spans[-1].text == formula
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.count(r"\(x \mathrm { \nobreak\  - \nobreak\  } \Delta y\)") == 1
    assert formula not in tex


def test_math_ties_are_distinct_from_relations_and_accents():
    assert _math(r"α~∼~\tilde{x}") == r"\(\alpha\nobreak\ \sim\nobreak\ \tilde{x}\)"
    assert _math("a~~b") == r"\(a\nobreak\ \nobreak\ b\)"


def test_reference_unicode_uses_copyable_symbols_without_parsing_the_title(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs

    heading = block(0, "heading", level=2, spans=(span("/h", "text", "References"),))
    entry = block(1, "reference", spans=(
        span("/a", "text", "[12] Smith. A study of α and β in neural networks. "),
        span("/b", "text", "αβ2 & 𝑥≤3", target="https://example.org/hidden"),
        span("/c", "code", r" \input{α} x^2"),
        span("/d", "text", "β", ("superscript",)),
    ))
    evidence = replace(subject[0].evidence, blocks=(heading, entry), assets=())
    doc = prepare_observed_document(evidence)
    unit, = doc.require_complete_units()
    assert unit.block_locator == heading.locator
    validate_render_inputs(doc, 450)
    restored = RestoredUnit(unit.digest, PIN, (RestoredSpan("text", "Referencias"),))
    tex = render_document(doc, (restored,), (PIN,))
    alpha = r"\tradSymbol{03b1}{\(\alpha\)}"
    beta = r"\tradSymbol{03b2}{\(\beta\)}"
    assert "[12] Smith. A study of " + alpha + " and " + beta + " in neural networks." in tex
    assert alpha + beta + r"2 \& \tradSymbol{d835dc65}{\(\mathit{x}\)}\tradSymbol{2264}{\(\leq\)}3" in tex
    assert r"\textbackslash{}input\{" + alpha + r"\} x\textasciicircum{}2" in tex
    assert r"\textsuperscript{" + beta + "}" in tex
    assert "example.org" not in tex and r"\input{α}" not in tex
    bad = replace(entry, spans=(span("/a", "text", "Unsupported ⨀ ⨁ \u2aff"),))
    with pytest.raises(ValueError, match="unsupported mathematical"):
        validate_render_inputs(prepare_observed_document(replace(evidence, blocks=(heading, bad))), 450)


@pytest.mark.parametrize("signal", ["sections", "running", "none", "sequence"])
def test_detached_title_needs_independent_support(subject, signal):
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import _numbered_titles

    def row(i, role, text, level=None):
        return block(i, role, level=level, spans=(span(f"/s{i}", "text", text),))

    blocks = [
        replace(row(0, "page_number", "7"), bbox=(.7, .1, .8, .14)),
        replace(row(1, "document_title", "Markets", 1), bbox=(.3, .16, .8, .21)),
        row(2, "heading", "7.1 Prices", 2),
        row(3, "heading", "7.1.1 Demand", 2),
        row(4, "heading", "7.3.1 Orphan", 2)]
    if signal in ("sections", "sequence"):
        blocks.append(row(5, "heading", "7.2 Income", 2))
    if signal == "running":
        blocks.append(row(5, "header", "7. Markets"))
    if signal == "sequence":
        blocks.append(replace(row(6, "page_number", "8"), page_number=2))
    titles, levels = _numbered_titles(tuple(blocks))
    if signal in ("none", "sequence"):
        assert not titles and not levels
        return
    assert titles == {1: "7"} and levels[3] == 3 and 4 not in levels
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=tuple(blocks), assets=()))
    units = doc.require_complete_units()
    assert all(u.block_locator != blocks[0].locator for u in units)
    rows = tuple(RestoredUnit(u.digest, u.digest, (RestoredSpan("text", "Mercados"),)) for u in units)
    for profile in ("article", "book"):
        tex = render_document(doc, rows, tuple(u.digest for u in units), document_class=profile)
        assert "Folio de origen: 7" not in tex and "7 Mercados" in tex
        assert tex.count(r"\chapter*") == int(profile == "book")
        if profile == "book":
            assert tex.count(r"\subsection*") == 1


def test_running_margin_retained_for_chapter_only(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import encode_document, decode_document

    def row(i, role, text, level=None):
        return replace(block(i, role, level=level, spans=(span(f"/s{i}", "text", text),)),
                       bbox=(.1, .1, .9, .12))

    blocks = (replace(row(0, "page_number", "17"), bbox=(.7, .03, .8, .05)),
              row(1, "document_title", "Markets", 1), row(2, "heading", "17.1 Prices", 2),
              row(3, "header", "17. Markets"), row(4, "header", "Unique information"))
    evidence = replace(subject[0].evidence, blocks=blocks, assets=(), editorial=())
    d = prepare_observed_document(evidence)
    assert decode_document(*encode_document(d)) == d
    units = d.require_complete_units()
    assert len(units) == 2 and d.blocks[3].decision.action == "preserve"
    assert d.scientific_problems and d.blocks[4].decision.action == "preserve"
    rows = tuple(RestoredUnit(u.digest, u.digest, (RestoredSpan("text", t),))
                 for u, t in zip(units, ("Mercados", "Precios"), strict=True))
    tex = render_document(d, rows, tuple(u.digest for u in units), document_class="book")
    assert "17 Mercados" in tex and tex.count(r"\chapter*") == 1
    assert tex.count("Cabecera de origen") == 1 and "Unique information" in tex
    legacy = prepare_observed_document(replace(evidence, editorial=None))
    assert len(decode_document(*encode_document(legacy)).require_complete_units()) == 2


@pytest.mark.parametrize("left", [.31, .42, .54])
def test_column_local_note_order_and_ambiguous_abstention(subject, left):
    from core.chunking.document_preparation import note_groups, prepare_observed_document
    def note(i, text, box):
        return replace(block(i, "footnote", spans=(span(f"/n{i}", "text", text),)), bbox=box)

    display = replace(block(0, "equation", asset="image.jpg", literal="x"),
                      bbox=(left+.08, .81, left+.16, .85))
    fragments = (display, note(1, "2. Second", (left, .72, .97, .82)),
                 note(2, "1. First", (.03, .83, left-.02, .88)),
                 note(3, "continued", (left, .86, .94, .90)))
    assert note_groups(fragments) == ({0: (2, 1, 0, 3)}, ())
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=fragments, editorial=()))
    units = doc.require_complete_units()
    rows = tuple(RestoredUnit(u.digest, u.digest, (RestoredSpan("text", t),))
                 for u, t in zip(units, ("2. Dos", "1. Uno", "fin"), strict=True))
    tex = render_document(doc, rows, tuple(u.digest for u in units))
    assert (tex.index(r"\begin{sourcefooter}") < tex.index("1. Uno") < tex.index("2. Dos")
            < tex.index(r"\includegraphics") < tex.index("footnotesize fin") < tex.index(r"\end{sourcefooter}"))
    for bad in (replace(display, bbox=None), replace(display, bbox=(.01, .72, .02, .75))):
        groups, warnings = note_groups((bad, *fragments[1:]))
        assert not groups and warnings
    assert not note_groups(fragments[:-1])[0]
    assert not note_groups((display, fragments[1], replace(fragments[1], locator="/dup"), fragments[3]))[0]


def test_render_only_correlated_punctuation_and_markup(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective
    from core.chunking.translation_quality import prose_warnings
    s = (span("/a", "text", "Study"), span("/b", "text", " (including "),
         span("/c", "math", "c_1 )"), span("/d", "text", " and "),
         span("/e", "math", "c_0 ;"), span("/f", "text", " then proceed."))
    b = block(0, "text", spans=s)
    d = prepare_observed_document(replace(subject[0].evidence, blocks=(b,), assets=(),
                                          editorial=(("/a", "italic", 0, "Study"),)))
    u, = d.require_complete_units()
    obj = prepare_objective(u)
    r = restore_objective(obj, "{v0}*Estudio*{v1} (incluye {v2}) y {v3}, luego siga.", obj.digest)
    tex = render_document(d, (r,), (obj.digest,))
    assert r"\textit{Estudio}" in tex and r"\))" not in tex and r"\)," not in tex
    assert any("MARKUP" in w for w in prose_warnings(u, r))
    assert any(s.text == "*Estudio*" for s in r.spans)
    nested = restore_objective(obj, "{v0}Estudio{v1} ((incluye {v2}) y {v3} luego siga.", obj.digest)
    assert r"\))" in render_document(d, (nested,), (obj.digest,))


def test_physical_inline_asset_and_note_call(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    png = blob(b"\x89PNG\r\n\x1a\n"+b"\0\0\0\0IEND\xaeB\x60\x82")
    asset = DerivedAsset(f"rendered/{png.sha256}.png", png)
    b = block(0, "text", spans=(span("/a", "text", "Equivalent "),
                               span("/b", "math", r"\mathbf{to}^{1}"),
                               span("/c", "math", r"\mathcal{Y}")))
    e = replace(subject[0].evidence, blocks=(b,), assets=(asset,),
                editorial=(("/b", "raised", 0, "to:1"), ("/c", "inline", 32000, asset.path),
                           ("/c", "review", 0, "math")))
    d = prepare_observed_document(e)
    assert d.scientific_problems and decode_document(*encode_document(d)) == d
    u, = d.require_complete_units()
    obj = prepare_objective(u)
    assert "Equivalent to{v0}{v1}" in obj.user_message
    r = restore_objective(obj, "Equivalente a{v0}{v1}", obj.digest)
    tex = render_document(d, (r,), (obj.digest,))
    assert r"\textsuperscript{1}" in tex and "32.000bp" in tex and png.sha256 in tex
    assert b.spans[2].text == r"\mathcal{Y}"
    marked = prepare_observed_document(replace(e, editorial=(*e.editorial, ("/c", "terminal", 0, "."))))
    assert decode_document(*encode_document(marked)) == marked
    marked_obj = prepare_objective(marked.require_complete_units()[0])
    for ending in ("", "."):
        result = restore_objective(marked_obj, "Equivalente a{v0}{v1}"+ending, marked_obj.digest)
        rendered = render_document(marked, (result,), (marked_obj.digest,))
        assert ".png}}." in rendered and ".png}}.." not in rendered
    with pytest.raises(ValueError):
        prepare_observed_document(replace(e, editorial=(("/c", "terminal", 0, "."),)))
    with pytest.raises(ValueError):
        prepare_observed_document(replace(e, editorial=(("/c", "inline", -1, asset.path),)))


@pytest.mark.parametrize("repeat", [False, True])
@pytest.mark.parametrize("styles", [("superscript",), ("bold", "superscript")])
def test_note_position_requires_unique_call(subject, repeat, styles):
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import _note_order

    def call(i):
        return block(i, "text", spans=(span(f"/p{i}", "text", "Reference,"),
                                      span(f"/m{i}", "text", "2", styles)))
    other = call(1) if repeat else block(1, "text", spans=(span("/body", "text", "Other text"),))
    note = replace(block(2, "footnote", spans=(span("/note", "text", "2. Note"),)),
                   bbox=(.2, .85, .8, .9))
    doc = prepare_observed_document(replace(subject[0].evidence, blocks=(call(0), other, note),
                                           editorial=(), assets=()))
    order, members = _note_order(doc, {note.locator: "2. Nota"})
    assert members == {2} and order == ([0, 1, 2] if repeat else [0, 2, 1])
    assert _note_order(doc, {note.locator: "3. Otra"})[0] == [0, 1, 2]


def test_repeated_editorial_margin_keeps_unique_content_once(subject):
    """Only a running header corroborated by an existing title may disappear."""
    from core.chunking.document_preparation import prepare_observed_document, running_margins
    from apps.lab.r5_t2_snapshot import decode_document, encode_document

    ev = subject[0].evidence
    title = replace(block(0, "document_title", level=1,
                          spans=(span("/title", "text", "Markets"),)),
                    bbox=(.1, .12, .9, .18))
    body = replace(block(1, "text", spans=(span("/body", "text", "Ordinary content"),)),
                   bbox=(.1, .3, .9, .6))
    first = replace(block(2, "footer", spans=(
        span("/f1", "text", "Journal name, volume 17, copyright notice"),)),
        bbox=(.1, .91, .9, .94))
    second = replace(block(0, "footer", spans=(
        span("/f2", "text", "Journal name, volume 17, copyright notice"),)),
        page_number=2, locator="/pages/1/blocks/0", bbox=(.1, .91, .9, .94))
    heading = replace(block(1, "header", spans=(span("/h1", "text", "17. Markets"),)),
                      page_number=2, locator="/pages/1/blocks/1", bbox=(.1, .02, .9, .04))
    evidence = replace(ev, blocks=(title, body, first, second, heading),
                       pages=(ObservedPage(1, 600, 800), ObservedPage(2, 600, 800)),
                       assets=(), editorial=())
    doc = prepare_observed_document(evidence)
    assert running_margins(evidence) == {second.locator, heading.locator}
    assert [b.decision.action for b in doc.blocks] == [
        "translate", "translate", "translate", "preserve", "preserve"]
    assert decode_document(*encode_document(doc)) == doc
    units = doc.require_complete_units()
    assert len(units) == 3
    rows = tuple(RestoredUnit(u.digest, u.digest, (RestoredSpan("text", value),))
                 for u, value in zip(
                     units, ("Mercados", "Contenido", "Revista, volumen 17, aviso legal"),
                     strict=True))
    tex = render_document(doc, rows, tuple(u.digest for u in units), document_class="book")
    assert tex.count("Revista, volumen 17, aviso legal") == 1
    assert tex.count("Pie de origen:") == 1
    assert "% running margin " + second.locator in tex
    assert "% running margin " + heading.locator in tex


@pytest.mark.parametrize("role", ("header", "footer"))
def test_repeated_non_title_margin_keeps_one_visible_occurrence(subject, role):
    from core.chunking.document_preparation import prepare_observed_document
    ev = subject[0].evidence
    prose = replace(block(0, "text", spans=(span("/p", "text", "Body"),)),
                    bbox=(.1, .2, .9, .8))
    top = (.02, .05) if role == "header" else (.91, .94)
    margin1 = replace(block(1, role, spans=(span("/m1", "text", "Unique editorial data"),)),
                      bbox=(.1, top[0], .9, top[1]))
    margin2 = replace(block(0, role, spans=(span("/m2", "text", "Unique editorial data"),)),
                      bbox=(.1, top[0], .9, top[1]), page_number=2,
                      locator="/pages/1/blocks/0")
    evidence = replace(ev, blocks=(prose, margin1, margin2), assets=(),
                       pages=(ObservedPage(1, 600, 800), ObservedPage(2, 600, 800)),
                       editorial=())
    doc = prepare_observed_document(evidence)
    first = "preserve" if role == "header" else "translate"
    assert [b.decision.action for b in doc.blocks] == ["translate", first, "preserve"]
    units = doc.require_complete_units()
    assert len(units) == (1 if role == "header" else 2)
    rows = tuple(RestoredUnit(u.digest, u.digest, (RestoredSpan("text", t),))
                 for u, t in zip(units, ("Cuerpo", "Datos")[:len(units)], strict=True))
    tex = render_document(doc, rows, tuple(u.digest for u in units))
    assert tex.count("Unique editorial data" if role == "header" else "Datos") == 1
    assert "% running margin " + margin2.locator in tex


@pytest.mark.parametrize("editorial", [None, ()])
@pytest.mark.parametrize("value", [None, "   ", "Research & Development 50%"])
def test_header_is_evidence_without_objective(subject, editorial, value):
    from apps.lab.r5_t2_snapshot import encode_document, decode_document
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs
    spans = () if value is None else (span("/h", "text", value, target=URL),)
    header = block(0, "header", spans=spans)
    body = block(1, "text", spans=(span("/p", "text", "Body"),))
    evidence = replace(subject[0].evidence, blocks=(header, body), assets=(), editorial=editorial)
    doc = prepare_observed_document(evidence)
    assert doc.evidence == evidence and decode_document(*encode_document(doc)) == doc
    assert doc.blocks[0].decision.action == "preserve" and doc.blocks[0].unit is None
    unit, = doc.require_complete_units()
    assert unit.block_locator == body.locator
    validate_render_inputs(doc, 400.)
    row = RestoredUnit(unit.digest, unit.digest, (RestoredSpan("text", "Cuerpo"),))
    tex = render_document(doc, (row,), (unit.digest,))
    assert tex.index(header.locator) < tex.index("Cuerpo") and URL not in tex
    if value and value.strip():
        label = r"{\footnotesize\textit{Cabecera de origen: }Research \& Development 50\%\par}"
        assert tex.count(label) == 1
        assert tex.index(r"\begin{sourceauxiliary}") < tex.index(label) < tex.index(
            r"\end{sourceauxiliary}") < tex.index("Cuerpo")
    else:
        assert "Cabecera de origen:" not in tex and r"\begin{sourceauxiliary}" not in tex
    with pytest.raises(ValueError, match="unsupported translate disposition"):
        prepare(evidence, ("translate", "translate"))


def test_empty_prose_still_fails_and_unsafe_header_is_rejected_before_generation(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs
    evidence = replace(subject[0].evidence, blocks=(block(0, "text"),), assets=(), editorial=())
    with pytest.raises(ValueError, match="empty selection"):
        prepare_observed_document(evidence)
    header = block(0, "header", spans=(span("/h", "text", "Unsafe\x00"),))
    body = block(1, "text", spans=(span("/p", "text", "Body"),))
    doc = prepare_observed_document(replace(evidence, blocks=(header, body)))
    with pytest.raises(ValueError, match="unsupported control"):
        validate_render_inputs(doc, 400.)


def test_connector_only_between_independent_equalities():
    from core.compiler.rendering.document_latex import _fragment
    for token, word in (("a n d", "y"), ("or", "o")):
        join = r"{ \mathrm { ~ " + token + " ~ } }"
        assert _fragment("math", "x=1 "+join+" y=2") == r"\(x=1\) "+word+r" \(y=2\)"
        for text in ("x "+join+" y", "x={a "+join+" b}=c", "x=1 "+join+" y"):
            assert _fragment("math", text).count(r"\(") == 1
    assert r"\mathrm{and}" in _fragment("math", r"x=\mathrm{and}")


@pytest.mark.parametrize("mark", [".", ",", ";"])
def test_terminal_math_boundary_keeps_one_mark(subject, mark):
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective
    b = block(0, "text", spans=(span("/a", "text", "Dimension "),
                               span("/b", "math", r"L \times d "+mark)))
    d = prepare_observed_document(replace(subject[0].evidence, blocks=(b,), assets=(), editorial=()))
    u, = d.require_complete_units()
    obj = prepare_objective(u)
    for tail in (mark, mark+"5", mark*3):
        r = restore_objective(obj, "Dimensión {v0}"+tail, obj.digest)
        tex = render_document(d, (r,), (obj.digest,))
        assert (mark+r"\)"+tail in tex) == (tail != mark)
        assert r.spans[-1].text == tail


@pytest.mark.parametrize("case", [
    "figure", "code", "table", "chart", "label", "panel", "same_width", "above",
    "one_peer", "other_lane", "same_font", "other_font", "mismatch", "second_caption",
])
def test_run_in_prose_after_visual(subject, case):
    import fitz
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.mineru_middle import _editorial
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    positives = ("figure", "code", "table", "chart")
    group = block(2, case if case in positives else "figure")
    visual = replace(block(0, "visual_body", parent=group.locator, literal="", asset="image.jpg"),
                     bbox=(.1 if case == "same_width" else .55, .35, .9, .8 if case == "above" else .55))
    title = {"label": "Figure 3.", "panel": "(a) Results."}.get(case, "Future work.")
    with fitz.open() as pdf:
        page = pdf.new_page(width=600, height=800)
        def paragraph(index, y, head, parent=None):
            face = "hebo"
            if parent:
                face = {"same_font": "helv", "other_font": "tibo"}.get(case, face)
            page.insert_text((75, y), head, fontname=face)
            page.insert_text((200, y), "We propose new methods.")
            if parent and case == "mismatch":
                head = "Other work."
            return replace(block(index, "caption" if parent else "text", parent=parent,
                                 spans=(span(f"/s{y}", "text", head + " We propose new methods."),)),
                           bbox=(.1, (y-22)/800, .8 if case == "other_lane" and not parent else .9, (y+12)/800))
        a = paragraph(0, 85, "Overview.")
        b = paragraph(1, 185, "Methods.")
        caption = paragraph(1, 510, title, group.locator)
        source = blob(pdf.tobytes())
    blocks = (b,) if case == "one_peer" else (a, b)
    assets = subject[0].evidence.assets
    if case == "code":
        visual = replace(visual, literal=None, asset_path="code/3.png")
        png = blob(b"\x89PNG\r\n\x1a\nfixture\0\0\0\0IEND\xaeB\x60\x82")
        assets = (DerivedAsset("code/3.png", png),)
    blocks += (group, visual, caption)
    if case == "second_caption":
        blocks += (block(2, "caption", parent=group.locator, spans=(span("/extra", "text", "Details"),)),)
    old = replace(subject[0].evidence, source=source, blocks=blocks, assets=assets)
    observed = _editorial(old)
    if case not in positives:
        assert observed == old
        return
    assert observed.editorial == ((caption.locator, "run_in", 0, a.locator + " " + b.locator),)
    assert observed.blocks == old.blocks
    doc = prepare_observed_document(observed)
    assert decode_document(*encode_document(doc)) == doc
    assert doc.scientific_problems.count(f"Revisar leyenda compuesta como prosa en {caption.locator}") == 1
    objs = tuple(prepare_objective(u) for u in doc.require_complete_units())
    replies = ("Resumen.", "Métodos.", "Trabajo futuro.")
    restored = tuple(restore_objective(o, t, o.digest) for o, t in zip(objs, replies, strict=True))
    tex = render_document(doc, restored, tuple(o.digest for o in objs), caption_alignment="center")
    assert tex.count("Trabajo futuro.") == 1
    assert tex.index(r"\end{sourcegroup}") < tex.index("Trabajo futuro.")
    assert "\nTrabajo futuro.\\par" in tex
    with pytest.raises(ValueError, match="invalid run-in evidence"):
        prepare_observed_document(replace(observed, editorial=((caption.locator, "run_in", 0, "wrong"),)))


def test_source_braces_are_protected_by_occurrence(subject):
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    paragraph = block(0, "text", spans=(span("/a", "text", "Take {red} or "),
                                        span("/b", "math", r"\{ x"),
                                        span("/c", "text", " if blue}.")))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    protected = [(p.kind, p.raw, p.selection.locator, p.selection.start, p.occurrence)
                 for p in unit.pieces if p.kind != "text"]
    assert protected == [("literal", "{", "/a", 5, 0), ("literal", "}", "/a", 9, 1),
                         ("math", r"\{ x", "/b", 0, 2), ("literal", "}", "/c", 8, 3)]
    obj = prepare_objective(unit)
    assert "Take {v0}red{v1} or {v2} if blue{v3}." in obj.user_message
    reply = "Tome {v0}rojo{v1} o {v2} si azul{v3}."
    restored = restore_objective(obj, reply, obj.digest)
    assert r"Tome \{rojo\} o \(\{ x\) si azul\}." in render_document(doc, (restored,), (obj.digest,))
    for bad in (reply + "}", reply + "{v4}", reply.replace("{v1}", ""), reply.replace("{v0}", "{v1}")):
        with pytest.raises(ValueError):
            restore_objective(obj, bad, obj.digest)


def test_single_math_note_stays_in_place_without_translation(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    paragraph = block(0, "text", spans=(span("/a", "text", "Read."),))
    formula = r"x < y \quad z > w"
    note = block(1, "footnote", spans=(span("/b", "math", formula),))
    evidence = replace(subject[0].evidence, blocks=(paragraph, note), assets=())
    doc = prepare_observed_document(evidence)
    assert doc.blocks[1].decision.action == "preserve"
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    restored = restore_objective(obj, "Lea.", obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.count(formula) == 1 and tex.index("Lea.") < tex.index(formula)
    mixed = replace(note, spans=(span("/c", "text", "See "), *note.spans))
    with pytest.raises(ValueError, match="unsupported preserve"):
        prepare(replace(evidence, blocks=(paragraph, mixed)), ("translate", "preserve"))
    for value in (r"\input{x}", r"\quad", r"x^{\quad}", r"\quadruple x"):
        unsafe = replace(note, spans=(span("/b", "math", value),))
        with pytest.raises(ValueError):
            validate_render_inputs(prepare_observed_document(replace(evidence, blocks=(paragraph, unsafe))), 400)


@pytest.mark.parametrize(("value", "tex"), [
    ("G(A | θ)", r"G(A \mid  \theta)"),
    ("I(·)", r"I(\cdot )"),
    ("sqrt(a·b)", r"\sqrt{a\cdot b}"),
])
def test_prose_function_round_trip(subject, value, tex):
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    paragraph = block(0, "text", spans=(span("/p", "text", f"Compare {value}."),))
    doc = prepare(replace(subject[0].evidence, blocks=(paragraph,), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    assert "Compare {v0}." in obj.user_message
    restored = restore_objective(obj, "Compare {v0}.", obj.digest)
    assert tex in render_document(doc, (restored,), (obj.digest,))


def test_parenthetical_prose_keeps_word_outside_marker(subject):
    from core.compiler.rendering.document_latex import _math
    from infra.adapters.index_translate_unit import prepare_objective

    assert _math("A^{*}") == r"\(A^{*}\)"
    paragraph = block(0, "text", spans=(span("/p", "text", "Thus (θ decreases)."),))
    evidence = replace(subject[0].evidence, blocks=(paragraph,), assets=())
    unit, = prepare(evidence, ("translate",)).require_complete_units()
    assert "Thus ({v0} decreases)." in prepare_objective(unit).user_message
    for raw in ("x(θ decreases)", "sqrt(·)", "F(A|)", "F(A|B|C)", "F(·", "F(A | B"):
        bad = replace(paragraph, spans=(span("/p", "text", f"Compare {raw}."),))
        with pytest.raises(ValueError, match="ambiguous mathematical expression at "):
            prepare(replace(evidence, blocks=(bad,)), ("translate",))


@pytest.mark.parametrize("role", ["text", "footnote"])
def test_untyped_display_keeps_pixels_and_native_transcript(subject, role):
    import fitz
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective
    from infra.adapters.mineru_middle import _editorial

    with fitz.open() as pdf:
        page = pdf.new_page(width=600, height=800)
        page.insert_text((80, 80), "Consider this example.")
        page.insert_text((81, 125), "(x+y) = a-b")
        source = blob(pdf.tobytes())
    intro = replace(block(0, "text", spans=(span("/a", "text", "Consider this example."),)),
                    bbox=(.1, .075, .5, .11))
    formula = replace(block(1, role, spans=(span("/b", "text", "(x+y) = a b"),)),
                      bbox=(.13, .14, .26, .165))
    original = replace(subject[0].evidence, source=source, blocks=(intro, formula), assets=())
    observed = _editorial(original)
    assert observed.blocks == original.blocks
    asset, = observed.assets
    doc = prepare_observed_document(observed)
    assert decode_document(*encode_document(doc)) == doc
    assert doc.blocks[1].decision.action == "preserve"
    assert any(formula.locator in s for s in doc.scientific_problems)
    validate_render_inputs(doc, 400)
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    restored = restore_objective(obj, "Consideremos este ejemplo.", obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.count(asset.evidence.sha256) == 1 and "a b" not in tex
    assert tex.index("Consideremos") < tex.index(asset.evidence.sha256)
    with pytest.raises(ValueError, match="asset coverage"):
        prepare_observed_document(replace(observed, assets=()))
    with pytest.raises(ValueError, match="display evidence"):
        prepare_observed_document(replace(observed, editorial=((formula.locator, "display", 240001, asset.path),)))


@pytest.mark.parametrize("value", ["If (x+y) = z", "2. (x+y) = z", "Explain (a+b) = c", "(a+b) = c or d"])
def test_mixed_prose_cannot_become_display(value):
    from core.chunking.document_preparation import display_candidate
    note = replace(block(0, "footnote", spans=(span("/b", "text", value),)), bbox=(.1, .1, .4, .2))
    assert not display_candidate(note)


def test_accent_run_requires_asset_and_keeps_outer_words(subject):
    from core.chunking.document_preparation import prepare_observed_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    png = blob(b"\x89PNG\r\n\x1a\n"+b"\0\0\0\0IEND\xaeB\x60\x82")
    asset = DerivedAsset(f"rendered/{png.sha256}.png", png)
    b = block(0, "text", spans=(span("/a", "text", "Compare (α, β′) today."),))
    facts = (("/a", "formula", 8, "(α, β′)"), ("/a/formula/8", "inline", 21000, asset.path))
    e = replace(subject[0].evidence, blocks=(b,), assets=(asset,), editorial=facts)
    doc = prepare_observed_document(e)
    unit, = doc.require_complete_units()
    obj = prepare_objective(unit)
    assert "Compare {v0} today." in obj.user_message
    restored = restore_objective(obj, "Compare {v0} hoy.", obj.digest)
    tex = render_document(doc, (restored,), (obj.digest,))
    assert tex.index("Compare") < tex.index(png.sha256) < tex.index("hoy.")
    for invalid in (facts[:1], facts[1:], (("/a", "formula", 9, "(α, β′)"), facts[1])):
        with pytest.raises(ValueError):
            prepare_observed_document(replace(e, editorial=invalid))


def test_math_before_parenthetical_prose_and_signed_integer(subject):
    from infra.adapters.index_translate_unit import prepare_objective
    para = block(0, "text", spans=(span("/a", "text", "Period t + 2 (after review), generation −3."),))
    doc = prepare(replace(subject[0].evidence, blocks=(para,), assets=()), ("translate",))
    assert "Period {v0} (after review), generation {v1}." in prepare_objective(doc.require_complete_units()[0]).user_message
    assert _math(r"x \colon y \: > z?") == r"\(x \colon y \: > z?\)"


@pytest.mark.parametrize("parts", [("O′Connor",), ("O", "′", "Con", "nor")])
def test_lexical_prime_keeps_original_and_source_runs(subject, parts):
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    spans = (span("/p", "text", "By "), *(span(f"/s{i}", "text", part, ("italic",) if part != "′" else ())
              for i, part in enumerate(parts)), span("/q", "text", ", today."))
    doc = prepare(replace(subject[0].evidence, blocks=(block(0, "text", spans=spans),), assets=()), ("translate",))
    unit, = doc.require_complete_units()
    literals = [p for p in unit.pieces if p.kind == "literal"]
    assert [(p.raw, p.selection.locator) for p in literals] == [(t, f"/s{i}") for i, t in enumerate(parts)]
    obj = prepare_objective(unit)
    reply = "Por " + "".join(f"{{v{p.occurrence}}}" for p in unit.pieces if p.kind != "text") + ", hoy."
    row = restore_objective(obj, reply, obj.digest)
    tex = render_document(doc, (row,), (obj.digest,))
    assert tex.count(r"\tradSymbol{2032}{\(\prime\)}") == 1 and "′" not in tex


@pytest.mark.parametrize("value", ["x′y", "x′sin", "A′B", "f′(x)", "x′", "a′Name_1", "a′Name = b", "β′Name"])
def test_lexical_prime_excludes_math(value):
    from core.chunking.prose_math import contextual_literals
    assert not list(contextual_literals(value))
