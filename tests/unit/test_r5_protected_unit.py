"""Independent focal witnesses for selection, binding and typed restoration."""
from dataclasses import replace
from hashlib import sha256

import pytest

from core.chunking.protected_unit import ProtectedUnitError, RestoredSpan, SelectedPiece, prepare_unit
from core.extraction.document_evidence import (
    EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage, ObservedSpan,
)
from infra.adapters.index_translate_unit import prepare_objective, restore_objective

pytestmark = pytest.mark.unit


def _blob(data: bytes) -> EvidenceBlob:
    return EvidenceBlob(sha256(data).hexdigest(), data)


def _fixture():
    spans = (ObservedSpan("a", "text", "Prior. Given ", (), None),
             ObservedSpan("b", "math", "x^{2},", (), None),
             ObservedSpan("c", "text", " , proceed. Next.", (), None))
    block = ObservedBlock("block", None, 1, 0, "text", "text", (0., 0., 1., 1.),
                          None, None, spans, None, None, None)
    evidence = ExtractionEvidence("synthetic", _blob(b"source"), _blob(b"receipt"),
                                  _blob(b"native"), _blob(b"official"),
                                  (ObservedPage(1, 100., 100.),), (block,), ())
    selection = (SelectedPiece("a", 7, 13, "Given "), SelectedPiece("b", 0, 6, "x^{2}"),
                 SelectedPiece("c", 0, 11, ", proceed."))
    return evidence, selection


def _prepare(evidence=None, selection=None, **overrides):
    default_evidence, default_selection = _fixture()
    evidence = default_evidence if evidence is None else evidence
    args = dict(source_sha256=evidence.source.sha256, native_sha256=evidence.native.sha256,
                reference_sha256=_blob(b"reviewed reference").sha256, block_locator="block",
                selection=default_selection if selection is None else selection)
    args.update(overrides)
    return prepare_unit(evidence, **args)


def test_explicit_selection_keeps_raw_and_correction_without_mutation():
    evidence, selection = _fixture()
    unit = _prepare(evidence, selection)
    assert tuple(p.raw for p in unit.pieces) == ("Given ", "x^{2},", " , proceed.")
    assert tuple(p.selection.adjudicated for p in unit.pieces) == ("Given ", "x^{2}", ", proceed.")
    assert tuple(p.occurrence for p in unit.pieces) == (None, 0, None)
    assert evidence == _fixture()[0]
    assert unit.digest == _prepare().digest
    assert unit.digest != _prepare(reference_sha256="a" * 64).digest
    assert unit.digest != _prepare(selection=(selection[0], replace(selection[1], adjudicated="x^{2},"), selection[2])).digest


@pytest.mark.parametrize("overrides", [
    {"source_sha256": "0" * 64}, {"native_sha256": "0" * 64},
    {"reference_sha256": "invalid"}, {"block_locator": "missing"},
])
def test_invalid_identity_or_locator(overrides):
    with pytest.raises(ProtectedUnitError):
        _prepare(**overrides)


def test_duplicate_block_or_span_and_nonleaf_rejected():
    evidence, selection = _fixture()
    block = evidence.blocks[0]
    variants = [(block, block), (replace(block, spans=(block.spans[0], *block.spans)),),
                (block, replace(block, locator="child", parent="block", spans=())),
                (block, replace(block, locator="other"))]
    for blocks in variants:
        with pytest.raises(ProtectedUnitError):
            _prepare(replace(evidence, blocks=blocks), selection)


@pytest.mark.parametrize("case", ["missing", "inverted", "outside", "gap", "overlap", "reverse",
                                  "cut_math", "cut_neighbor", "bool_offset", "empty", "no_math", "no_prose"])
def test_invalid_intervals_and_ineligible_units(case):
    evidence, (a, b, c) = _fixture()
    cases = {"missing": (a, replace(b, locator="unknown"), c),
             "inverted": (replace(a, start=13, end=7), b, c),
             "outside": (a, b, replace(c, end=100)), "gap": (a, c),
             "overlap": (a, a, b, c), "reverse": (c, b, a),
             "cut_math": (a, replace(b, end=5), c),
             "cut_neighbor": (replace(a, end=12), b, c),
             "bool_offset": (a, b, replace(c, start=False)), "empty": (),
             "no_math": (a,), "no_prose": (b,)}
    with pytest.raises(ProtectedUnitError):
        _prepare(evidence, cases[case])


@pytest.mark.parametrize("case", ["role", "link", "style", "code", "brace", "control", "raw_brace"])
def test_unsupported_content_rejected(case):
    evidence, (a, b, c) = _fixture()
    block = evidence.blocks[0]
    spans = block.spans
    if case == "role":
        block = replace(block, role="caption")
    elif case == "link":
        block = replace(block, spans=(replace(spans[0], link_target="https://example.org"), *spans[1:]))
    elif case == "style":
        block = replace(block, spans=(replace(spans[0], styles=("bold",)), *spans[1:]))
    elif case == "code":
        block = replace(block, spans=(spans[0], replace(spans[1], kind="code"), spans[2]))
    elif case == "brace":
        a = replace(a, adjudicated="Given {v0} ")
    elif case == "control":
        a = replace(a, adjudicated="Given \x00")
    else:
        block = replace(block, spans=(replace(spans[0], text="Prior. Giv{n "), *spans[1:]))
    with pytest.raises(ProtectedUnitError):
        _prepare(replace(evidence, blocks=(block,)), (a, b, c))


def test_multiple_equal_literals_have_distinct_occurrences_and_restore():
    evidence, (a, b, c) = _fixture()
    block = evidence.blocks[0]
    extra = replace(block.spans[1], locator="d")
    unit = _prepare(replace(evidence, blocks=(replace(block, spans=(*block.spans[:2], extra, block.spans[2])),)),
                    (a, b, replace(b, locator="d"), c))
    math = [p for p in unit.pieces if p.kind == "math"]
    assert math[0].selection.adjudicated == math[1].selection.adjudicated
    assert [(p.selection.locator, p.occurrence) for p in math] == [("b", 0), ("d", 1)]
    objective = prepare_objective(unit)
    assert "Given {v0}{v1}, proceed." in objective.user_message
    result = restore_objective(objective, "Dado {v0} y {v1}, proceda.", objective.digest)
    assert [(s.locator, s.occurrence, s.text) for s in result.spans if s.kind == "math"] == [
        ("b", 0, "x^{2}"), ("d", 1, "x^{2}")]
    for response in ("Dado {v0}", "Dado {v0}{v0}{v1}", "Dado {v1}{v0}",
                     "Dado {v0}{v1}{v2}", "Dado {v0}{v1}{v 2}", "{v0}{v1}"):
        with pytest.raises(ProtectedUnitError):
            restore_objective(objective, response, objective.digest)


def test_native_prompt_and_typed_restoration():
    objective = prepare_objective(_prepare())
    expected = ("请将以下英语文本翻译成西班牙语，并且严格遵循所有约束要求。\n\n"
                "【源文】\nGiven {v0}, proceed.\n\n"
                "【约束要求】\n1. 【硬性要求】保留原文中的占位符 {v0}，不得修改、遗漏或重复，并保持其在译文中的语义关系。\n\n"
                "只输出译文，不要有任何额外说明。")
    assert objective.user_message == expected
    assert "x^{2}" not in objective.user_message
    restored = restore_objective(objective, "Dado {v0}, proceda.", objective.digest)
    assert restored.spans == (RestoredSpan("text", "Dado "), RestoredSpan("math", "x^{2}", "b", 0),
                              RestoredSpan("text", ", proceda."))
    assert restored.unit_digest == objective.unit.digest and restored.objective_digest == objective.digest
    assert restored.scientific_admission == "NOT_EVALUATED"


@pytest.mark.parametrize("response", ["", "Dado x", "{v0}", " {v0} ", "{v0} y {v0}",
                                      "Dado {v1}", "Dado {V0}", "Dado {v0} {v1}",
                                      "Dado {v0} {v 1}", "Dado {v0}\x00", "Dado {v0}\ufffd"])
def test_invalid_response(response):
    objective = prepare_objective(_prepare())
    with pytest.raises(ProtectedUnitError):
        restore_objective(objective, response, objective.digest)


def test_wrong_objective_or_modified_message_rejected():
    objective = prepare_objective(_prepare())
    tampered = replace(objective, user_message=objective.user_message + "!")
    for obj, digest in ((objective, "a" * 64), (tampered, tampered.digest)):
        with pytest.raises(ProtectedUnitError, match="objective identity"):
            restore_objective(obj, "Dado {v0}, proceda.", digest)


@pytest.mark.parametrize("response", ["Dado {v0}, no proceda.", "Dado {v0}"])
def test_structural_restoration_does_not_adjudicate_semantics_or_completeness(response):
    objective = prepare_objective(_prepare())
    result = restore_objective(objective, response, objective.digest)
    assert result.scientific_admission == "NOT_EVALUATED"
    assert "".join("{v0}" if s.kind == "math" else s.text for s in result.spans) == response
