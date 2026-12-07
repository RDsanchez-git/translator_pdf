"""Focal composition tests. No compilation or scientific admission."""
from dataclasses import replace

import pytest

from core.chunking.protected_unit import ProtectedUnit, RestoredSpan, RestoredUnit, SelectedPiece, UnitPiece
from core.compiler.rendering.implementations import LatexEscaper as HistoricalEscaper
from core.compiler.rendering.latex_text import LatexEscaper, render_restored_paragraph

pytestmark = pytest.mark.unit
DIGEST = "a" * 64
LOCATOR = "/pages/0/blocks/0/content/1"
FORMULA = r"\mathbb { R } ^ { 2 }"


@pytest.fixture
def subject():
    unit = ProtectedUnit(DIGEST, DIGEST, DIGEST, "/pages/0/blocks/0", (
        UnitPiece(SelectedPiece("/pages/0/blocks/0/content/0", 0, 5, "Basis"), "text", "Basis", None),
        UnitPiece(SelectedPiece(LOCATOR, 0, len(FORMULA), FORMULA), "math", FORMULA, 0),
    ))
    restored = RestoredUnit(unit.digest, DIGEST, (
        RestoredSpan("text", r"θ y 50% de $x$ \input: "),
        RestoredSpan("math", FORMULA, LOCATOR, 0),
        RestoredSpan("text", ". Cambio de base."),
    ))
    return unit, restored


def render(subject):
    unit, restored = subject
    return render_restored_paragraph(restored, unit, DIGEST)


def test_direct_spans_and_existing_escaper(subject):
    assert LatexEscaper is HistoricalEscaper
    assert render(subject) == (
        r"θ y 50\% de \$x\$ \textbackslash{}input: \(\mathbb { R } ^ { 2 }\). Cambio de base."
    )


@pytest.mark.parametrize("field", ["unit_digest", "objective_digest"])
def test_identity_mismatch(subject, field):
    unit, restored = subject
    with pytest.raises(ValueError, match="render identity"):
        render((unit, replace(restored, **{field: "b" * 64})))


@pytest.mark.parametrize("change", [
    {"locator": "/other"}, {"occurrence": 1}, {"occurrence": False},
    {"text": r"\mathbb{R}^{3}"},
])
def test_math_binding(subject, change):
    unit, restored = subject
    spans = (restored.spans[0], replace(restored.spans[1], **change), restored.spans[2])
    with pytest.raises(ValueError, match="protected math mismatch"):
        render((unit, replace(restored, spans=spans)))


@pytest.mark.parametrize("formula", [
    r"\input{file}", r"\mathbb{R}^{2}\input{file}", r"\mathbb{R}^{-1}",
    r"\mathbb{RR}^{2}", r"\mathbb{R}^{12345}", r"\mathbb{R}^{2}%",
    r"\mathbb{R}^{2}\)", r"\theta",
])
def test_unadmitted_math(subject, formula):
    unit, restored = subject
    p = unit.pieces[1]
    unit = replace(unit, pieces=(unit.pieces[0], replace(
        p, raw=formula, selection=replace(p.selection, adjudicated=formula, end=len(formula)))))
    spans = (restored.spans[0], replace(restored.spans[1], text=formula), restored.spans[2])
    with pytest.raises(ValueError, match="unsupported focal mathematics"):
        render((unit, replace(restored, unit_digest=unit.digest, spans=spans)))


@pytest.mark.parametrize("change", [{"text": "x\nz"}, {"text": "{v0}"}, {"locator": LOCATOR},
                                     {"occurrence": 0}])
def test_prose_contract(subject, change):
    unit, restored = subject
    spans = (replace(restored.spans[0], **change), *restored.spans[1:])
    with pytest.raises(ValueError):
        render((unit, replace(restored, spans=spans)))


@pytest.mark.parametrize("indices", [(0, 2), (0, 1, 1, 2), (1,)])
def test_coverage(subject, indices):
    unit, restored = subject
    with pytest.raises(ValueError, match="incomplete restored paragraph"):
        render((unit, replace(restored, spans=tuple(restored.spans[i] for i in indices))))


def test_focal_renderer_rejects_link_even_if_response_omits_it(subject):
    unit, restored = subject
    url = "https://example.org"
    link = UnitPiece(SelectedPiece("/link", 0, len(url), url), "link", url, 1)
    unit = replace(unit, pieces=(*unit.pieces, link))
    with pytest.raises(ValueError, match="unsupported focal link"):
        render((unit, replace(restored, unit_digest=unit.digest)))


def test_focal_renderer_rejects_subscript_even_if_response_omits_it(subject):
    unit, restored = subject
    subscript = UnitPiece(SelectedPiece("/subscript", 0, 1, "U"), "subscript", "U", 1)
    unit = replace(unit, pieces=(*unit.pieces, subscript))
    with pytest.raises(ValueError, match="unsupported focal subscript"):
        render((unit, replace(restored, unit_digest=unit.digest)))
