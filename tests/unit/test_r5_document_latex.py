"""Composition contract; no compiler or scientific acceptance in these tests."""
from dataclasses import replace
from hashlib import sha256

import pytest

from core.chunking.document_preparation import BlockDecision, prepare_document
from core.chunking.protected_unit import RestoredSpan, RestoredUnit
from core.compiler.rendering.document_latex import render_document, _math, _url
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
