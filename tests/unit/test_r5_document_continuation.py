"""Causal continuity tests; no scientific admission, model or compilation."""
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path

import pytest

from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import BlockAction, BlockDecision, prepare_document
from core.chunking.protected_unit import ContinuedUnit, ProtectedUnitError, combine_continued_units
from core.compiler.rendering.document_latex import render_document
from core.extraction.document_evidence import (
    DerivedAsset, EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage, ObservedSpan,
)
from infra.adapters.index_translate_unit import prepare_objective, restore_objective

pytestmark = pytest.mark.unit


def _blob(data: bytes) -> EvidenceBlob:
    return EvidenceBlob(sha256(data).hexdigest(), data)


def _text(page: int, index: int, before: str, after: str = "", *, continued: bool | None = None) -> ObservedBlock:
    loc = f"/pages/{page - 1}/blocks/{index}"
    spans = (ObservedSpan(loc + "/content/0", "text", before, (), None),)
    if after:
        spans += (ObservedSpan(loc + "/content/1", "math", "x^2", (), None),
                  ObservedSpan(loc + "/content/2", "text", after, (), None))
    return ObservedBlock(loc, None, page, index, "text", "text", None, None, continued,
                         spans, None, None, None)


def _fixture() -> tuple[ExtractionEvidence, tuple[BlockDecision, ...]]:
    first = _text(1, 0, "Given ", " the value")
    folio = replace(_text(1, 1, "1"), role="page_number", native_kind="page_number")
    second = _text(2, 0, "depends on ", " today.", continued=True)
    other = _text(2, 1, "Independent paragraph.")
    asset = DerivedAsset("images/e.jpg", _blob(b"\xff\xd8\xffsynthetic\xff\xd9"))
    display = replace(_text(2, 2, "unused"), role="equation", native_kind="equation",
                      spans=(), literal="x^2", asset_path=asset.path)
    blocks = (first, folio, second, other, display)
    ev = ExtractionEvidence("test", _blob(b"pdf"), _blob(b"receipt"), _blob(b"native"),
                            _blob(b"export"), (ObservedPage(1, 100, 100), ObservedPage(2, 100, 100)),
                            blocks, (asset,))
    actions: tuple[BlockAction, ...] = ("translate", "preserve", "continue", "translate", "preserve")
    decisions = tuple(BlockDecision(b.locator, a, "explicit synthetic reference")
                      for b, a in zip(blocks, actions, strict=True))
    return ev, decisions


def _prepare(ev, decisions):
    return prepare_document(ev, source_sha256=ev.source.sha256, native_sha256=ev.native.sha256,
                            reference_sha256="a" * 64, decisions=decisions, problems=())


def test_continued_objective_and_render_preserve_fragments_folio_and_asset():
    ev, decisions = _fixture()
    document = _prepare(ev, decisions)
    unit, other = document.require_complete_units()
    assert isinstance(unit, ContinuedUnit)
    assert unit.members == (ev.blocks[0].locator, ev.blocks[2].locator)
    assert unit.joins == (3,)
    assert document.blocks[2].unit is None and document.evidence is ev
    assert tuple(p.selection.locator for p in unit.pieces) == tuple(s.locator for b in (ev.blocks[0], ev.blocks[2]) for s in b.spans)
    assert tuple(p.raw for p in unit.pieces) == tuple(s.text for b in (ev.blocks[0], ev.blocks[2]) for s in b.spans)
    assert [p.occurrence for p in unit.pieces if p.kind == "math"] == [0, 1]
    assert "members" not in asdict(other) and "joins" not in asdict(other)
    objective, independent = prepare_objective(unit), prepare_objective(other)
    assert "Given {v0} the value depends on {v1} today." in objective.user_message
    response = "Dado {v0}, el valor depende de {v1} hoy."
    restored = restore_objective(objective, response, objective.digest)
    tex = render_document(document, (restored, restore_objective(independent, "Párrafo independiente.", independent.digest)),
                          (objective.digest, independent.digest))
    assert tex.count(r"Dado \(x^2\), el valor depende de \(x^2\) hoy.") == 1
    for block in ev.blocks:
        assert tex.count("% source " + block.locator + "\n") == 1
    assert tex.count("Folio de origen: 1") == 1
    assert tex.count(ev.assets[0].evidence.sha256 + ".jpg") == 1
    assert tex.count("Párrafo independiente.") == 1


@pytest.mark.parametrize("mutation", ["absent", "false", "same_page", "gap", "orphan", "barrier", "unresolved", "wrong_role", "hyphen", "folio_page", "omit", "reorder", "old_translate"])
def test_invalid_continuations(mutation):
    ev, decisions = _fixture()
    blocks = list(ev.blocks)
    rows = list(decisions)
    if mutation == "absent":
        blocks[2] = replace(blocks[2], reported_continuation=None)
    elif mutation == "false":
        blocks[2] = replace(blocks[2], reported_continuation=False)
    elif mutation == "same_page":
        blocks[2] = replace(blocks[2], page_number=1)
    elif mutation == "gap":
        ev = replace(ev, pages=(*ev.pages, ObservedPage(3, 100, 100)))
        blocks[2] = replace(blocks[2], page_number=3)
    elif mutation == "orphan":
        blocks, rows = blocks[2:], rows[2:]
    elif mutation == "barrier":
        blocks[1] = replace(blocks[1], role="heading", native_kind="paragraph_title", reported_level=2)
        rows[1] = replace(rows[1], action="translate")
    elif mutation == "unresolved":
        rows[0] = replace(rows[0], action="unresolved")
    elif mutation == "wrong_role":
        blocks[2] = replace(blocks[2], role="heading")
    elif mutation == "hyphen":
        blocks[0] = replace(blocks[0], spans=(*blocks[0].spans[:-1], replace(blocks[0].spans[-1], text="the val-")))
    elif mutation == "folio_page":
        blocks[1] = replace(blocks[1], page_number=2)
    elif mutation == "omit":
        rows.pop(2)
    elif mutation == "reorder":
        rows[0], rows[2] = rows[2], rows[0]
    else:
        rows[2] = replace(rows[2], action="translate")
    with pytest.raises(ProtectedUnitError):
        _prepare(replace(ev, blocks=tuple(blocks)), tuple(rows))


@pytest.mark.parametrize("response", ["Sólo {v0}", "{v0} {v1} {v1}", "{v1} y {v0}", "{v0} y {v2}"])
def test_continued_markers_fail_closed(response):
    objective = prepare_objective(_prepare(*_fixture()).require_complete_units()[0])
    with pytest.raises(ProtectedUnitError):
        restore_objective(objective, response, objective.digest)


def test_old_fragment_identity_cannot_confirm_continued_objective():
    ev, decisions = _fixture()
    continued = _prepare(ev, decisions).require_complete_units()[0]
    standalone = _prepare(replace(ev, blocks=(ev.blocks[0],), assets=()), decisions[:1]).require_complete_units()[0]
    old, new = prepare_objective(standalone), prepare_objective(continued)
    assert old.digest != new.digest and old.unit.digest != new.unit.digest
    with pytest.raises(ProtectedUnitError, match="objective identity mismatch"):
        restore_objective(new, "Dado {v0}, el valor depende de {v1}.", old.digest)


@pytest.mark.parametrize("contract", [prep.DOCUMENT_REFERENCE_CONTRACT, prep.DOCUMENT_REFERENCE_V2, prep.DOCUMENT_REFERENCE_V3])
def test_only_v3_admits_explicit_continue(monkeypatch, tmp_path: Path, contract):
    ev, decisions = _fixture()
    calls = []

    def admit(*args, **kwargs):
        calls.append(1)
        return ev

    monkeypatch.setattr(prep, "admit_capture", admit)
    reference = {"contract": contract, "source_sha256": ev.source.sha256,
                 "native_sha256": ev.native.sha256, "receipt_sha256": ev.receipt.sha256,
                 "aggregate_sha256": "b" * 64, "decisions": [asdict(d) for d in decisions],
                 "problems": [], "reference": {"scope": "synthetic"}}
    if contract != prep.DOCUMENT_REFERENCE_CONTRACT:
        reference["scientific_problems"] = ["not scientifically evaluated"]
    raw = json.dumps(reference).encode()
    if contract == prep.DOCUMENT_REFERENCE_V3:
        prepared = prep.prepare_capture_document(tmp_path, ev.source.data, tmp_path, raw, prep.sha(raw))
        assert isinstance(prepared.require_complete_units()[0], ContinuedUnit)
        assert calls == [1] and prepared.scientific_problems == ("not scientifically evaluated",)
    else:
        with pytest.raises(ProtectedUnitError, match="invalid block decision"):
            prep.prepare_capture_document(tmp_path, ev.source.data, tmp_path, raw, prep.sha(raw))
        assert not calls


def test_three_page_chain_without_folio_uses_one_objective_and_existing_spaces():
    ev, _ = _fixture()
    first = _text(1, 0, "First ")
    second = _text(2, 0, "fragment ", continued=True)
    third = _text(3, 0, "continues.", continued=True)
    ev = replace(ev, pages=(*ev.pages, ObservedPage(3, 100, 100)), blocks=(first, second, third), assets=())
    decisions = (BlockDecision(first.locator, "translate", "synthetic"),
                 BlockDecision(second.locator, "continue", "synthetic"),
                 BlockDecision(third.locator, "continue", "synthetic"))
    unit, = _prepare(ev, decisions).require_complete_units()
    assert isinstance(unit, ContinuedUnit) and unit.members == tuple(b.locator for b in ev.blocks)
    assert unit.joins == (1, 2)
    assert prepare_objective(unit).user_message.endswith("\n\nFirst fragment continues.")


def test_changed_literal_cannot_be_combined():
    ev, decisions = _fixture()
    first, second = ev.blocks[0], replace(ev.blocks[2], reported_continuation=None)
    ev = replace(ev, blocks=(first, second), assets=())
    left, right = _prepare(ev, (decisions[0], replace(decisions[2], action="translate"))).require_complete_units()
    piece = right.pieces[0]
    changed = replace(right, pieces=(replace(piece, selection=replace(piece.selection, adjudicated="changed")), *right.pieces[1:]))
    with pytest.raises(ProtectedUnitError, match="changed continuation literal"):
        combine_continued_units((left, changed))


@pytest.mark.parametrize("left_kind,right_kind,left_text,right_text,expected", [
    ("math", None, "Given ", "continues.", "Given {v0} continues."),
    (None, "math", "Given", " continues.", "Given {v0} continues."),
    ("subscript", None, "Given ", "continues.", "Given {v0} continues."),
    (None, "subscript", "Given", " continues.", "Given {v0} continues."),
    ("math", "subscript", "Given ", " continues.", "Given {v0} {v1} continues."),
    ("math", None, "Given ", " continues.", "Given {v0} continues."),
    (None, "math", "Given ", " continues.", "Given {v0} continues."),
])
def test_f111_01_separator_uses_effective_message(left_kind, right_kind, left_text, right_text, expected):
    ev, decisions = _fixture()
    first, second = _text(1, 0, left_text), _text(2, 0, right_text, continued=True)

    def protected(block, kind, literal):
        return ObservedSpan(block.locator + "/content/1", "math" if kind == "math" else "text",
                            literal, ("subscript",) if kind == "subscript" else (), None)

    if left_kind:
        first = replace(first, spans=(*first.spans, protected(first, left_kind, "x^2 " if left_kind == "math" else "i ")))
    if right_kind:
        second = replace(second, spans=(protected(second, right_kind, " x^2" if right_kind == "math" else " i"), *second.spans))
    ev = replace(ev, blocks=(first, second), assets=())
    unit, = _prepare(ev, (decisions[0], decisions[2])).require_complete_units()
    before = asdict(unit)
    objective = prepare_objective(unit)
    assert objective.user_message.split("【源文】\n", 1)[1].split("\n\n【约束要求】", 1)[0] == expected
    assert asdict(unit) == before
    restored = restore_objective(objective, expected, objective.digest)
    assert [(s.kind, s.text, s.locator, s.occurrence) for s in restored.spans if s.kind != "text"] == [
        (p.kind, p.raw, p.selection.locator, p.occurrence) for p in unit.pieces if p.kind != "text"]
