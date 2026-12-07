"""Complete synthetic capture and causal preparation negatives; no model or SDK."""
from dataclasses import replace
import json

import pytest

from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import prepare_document
from core.chunking.protected_unit import ProtectedUnitError
from infra.adapters.index_translate_unit import restore_objective
from infra.adapters.mineru_middle import EvidenceError
from tests.unit import test_r5_mineru_middle as capture_fixture

pytestmark = pytest.mark.unit


@pytest.fixture
def captured(tmp_path, monkeypatch):
    original = capture_fixture._fixture

    def fixture():
        pdf, native = original(page_count=2)
        block = native["pages"][0]["blocks"][0]
        block.pop("continues_prev")
        block["content"] = [
            {"type": "text", "content": "Given "},
            {"type": "equation_inline", "content": "x^2"},
            {"type": "text", "content": " and "},
            {"type": "equation_inline", "content": "x^2"},
            {"type": "text", "content": ", proceed."},
        ]
        native["pages"][1]["blocks"] = [
            {"type": "paragraph_title", "index": 0, "level": 2, "bbox": [0.1, 0.1, 0.8, 0.2],
             "content": [{"type": "text", "content": "Conclusion"}]},
            {"type": "page_number", "index": 1, "bbox": [0.1, 0.9, 0.2, 0.95],
             "content": [{"type": "text", "content": "2"}]},
        ]
        return pdf, native

    monkeypatch.setattr(capture_fixture, "_fixture", fixture)
    case, source, receipt, aggregate, aggregate_sha = capture_fixture._supervised_capture(tmp_path.resolve())
    native = (case / "capture/native_middle.json").read_bytes()
    prefix = "/pages/0/blocks/"
    locators = [prefix + "0", prefix + "1", prefix + "1/content/0", prefix + "1/content/1",
                "/pages/1/blocks/0", "/pages/1/blocks/1"]
    actions = ["translate", "group", "translate", "preserve", "translate", "preserve"]
    ref = {"contract": prep.DOCUMENT_REFERENCE_CONTRACT, "source_sha256": prep.sha(source),
           "native_sha256": prep.sha(native), "receipt_sha256": receipt, "aggregate_sha256": aggregate_sha,
           "decisions": [{"locator": loc, "action": action, "reason": "synthetic reference"}
                         for loc, action in zip(locators, actions)],
           "problems": [], "reference": {"scope": "complete synthetic capture, not scientific truth"}}
    return case, source, aggregate, ref


def prepare(captured):
    case, source, aggregate, ref = captured
    raw = json.dumps(ref).encode()
    return prep.prepare_capture_document(case, source, aggregate, raw, prep.sha(raw))


def test_complete_capture_once_and_all_objectives(captured, monkeypatch):
    original = prep.admit_capture
    calls = []

    def counted(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(prep, "admit_capture", counted)
    document = prepare(captured)
    objectives = prep.prepare_document_objectives(document)
    assert calls == [1]
    assert len(document.evidence.pages) == 2
    assert len(document.blocks) == 6
    assert tuple(b.decision.locator for b in document.blocks) == tuple(b.locator for b in document.evidence.blocks)
    assert tuple(o.unit.block_locator for o in objectives) == (
        "/pages/0/blocks/0", "/pages/0/blocks/1/content/0", "/pages/1/blocks/0")
    assert all(p.raw == p.selection.adjudicated for o in objectives for p in o.unit.pieces)
    assert all(o.unit.reference_sha256 == document.reference_sha256 for o in objectives)
    assert document.evidence.blocks[2].parent == document.evidence.blocks[3].parent == document.evidence.blocks[1].locator
    assert document.evidence.assets[0].evidence.data == b"synthetic asset bytes"
    assert "Given {v0} and {v1}, proceed." in objectives[0].user_message
    assert objectives[1].user_message.endswith("\n\nCaption")
    assert objectives[2].user_message.endswith("\n\nConclusion")
    plain = restore_objective(objectives[2], "Conclusión", objectives[2].digest)
    assert plain.spans[0].text == "Conclusión" and plain.scientific_admission == "NOT_EVALUATED"
    with pytest.raises(ProtectedUnitError):
        restore_objective(objectives[2], "Conclusión {v0}", objectives[2].digest)


@pytest.mark.parametrize("mutation", ["omit", "duplicate", "reorder", "unknown", "partial",
                                     "preserve_prose", "group_leaf", "translate_asset", "empty_reason"])
def test_bad_dispositions(captured, mutation):
    rows = captured[3]["decisions"]
    if mutation == "omit":
        rows.pop()
    elif mutation == "duplicate":
        rows[1] = rows[0].copy()
    elif mutation == "reorder":
        rows[0], rows[1] = rows[1], rows[0]
    elif mutation == "unknown":
        rows[0]["locator"] = "/missing"
    elif mutation == "partial":
        rows[0]["selection"] = []
    elif mutation == "preserve_prose":
        rows[0]["action"] = "preserve"
    elif mutation == "group_leaf":
        rows[0]["action"] = "group"
    elif mutation == "translate_asset":
        rows[3]["action"] = "translate"
    else:
        rows[0]["reason"] = " "
    with pytest.raises(ProtectedUnitError):
        prepare(captured)


@pytest.mark.parametrize("field", ["source_sha256", "native_sha256", "receipt_sha256", "aggregate_sha256"])
def test_reference_binding(captured, field):
    captured[3][field] = "0" * 64
    with pytest.raises((ProtectedUnitError, EvidenceError)):
        prepare(captured)


def test_reference_pin(captured):
    case, source, aggregate, ref = captured
    raw = json.dumps(ref).encode()
    with pytest.raises(ProtectedUnitError, match="evidence identity"):
        prep.prepare_capture_document(case, source, aggregate, raw + b" ", prep.sha(raw))


@pytest.mark.parametrize("issue", ["block", "physical"])
def test_unresolved_blocks_complete_consumer(captured, issue):
    if issue == "block":
        captured[3]["decisions"][2].update(action="unresolved", reason="caption ownership not resolved")
    else:
        captured[3]["problems"] = ["physical content missing from observations"]
    document = prepare(captured)
    assert len(document.blocks) == 6
    assert document.evidence.blocks[2].spans[0].text == "Caption"
    with pytest.raises(ProtectedUnitError, match="unresolved document"):
        prep.prepare_document_objectives(document)


def reprepare(document, evidence):
    return prepare_document(evidence, source_sha256=document.evidence.source.sha256,
                            native_sha256=document.evidence.native.sha256,
                            reference_sha256=document.reference_sha256,
                            decisions=tuple(b.decision for b in document.blocks), problems=document.problems)


@pytest.mark.parametrize("kind", ["style", "link", "code", "continuation", "missing_asset",
                                 "extra_asset", "orphan", "wrong_page", "duplicate_span", "empty_leaf"])
def test_invalid_evidence_or_unsupported_translation(captured, kind):
    document = prepare(captured)
    evidence = document.evidence
    first, *rest = evidence.blocks
    if kind == "missing_asset":
        evidence = replace(evidence, assets=())
    elif kind == "extra_asset":
        evidence = replace(evidence, assets=(*evidence.assets, replace(evidence.assets[0], path="images/other.jpg")))
    elif kind == "orphan":
        rest[1] = replace(rest[1], parent="/missing")
    elif kind == "wrong_page":
        rest[1] = replace(rest[1], page_number=3)
    elif kind == "continuation":
        first = replace(first, reported_continuation=True)
    elif kind == "empty_leaf":
        first = replace(first, spans=())
    else:
        span = first.spans[0]
        changes = {"style": {"styles": ("bold",)}, "link": {"link_target": "https://example.org"},
                   "code": {"kind": "code"}, "duplicate_span": {"locator": first.spans[1].locator}}
        first = replace(first, spans=(replace(span, **changes[kind]), *first.spans[1:]))
    evidence = replace(evidence, blocks=(first, *rest))
    with pytest.raises(ValueError):
        reprepare(document, evidence)


def test_literal_link_with_math(captured):
    document = prepare(captured)
    evidence = document.evidence
    first, *rest = evidence.blocks
    link = replace(first.spans[0], locator=first.locator + "/literal-link",
                   text="https://example.org", link_target="https://example.org")
    evidence = replace(evidence, blocks=(replace(first, spans=(*first.spans, link)), *rest))
    prepared = reprepare(document, evidence)
    objective = prep.prepare_document_objectives(prepared)[0]
    assert "{v0} and {v1}, proceed.{v2}" in objective.user_message
    restored = restore_objective(objective, "Dados {v0} y {v1}, siga. {v2}", objective.digest)
    assert [(s.kind, s.text, s.locator, s.occurrence) for s in restored.spans if s.kind == "link"] == [
        ("link", link.text, link.locator, 2)]
    for response in ("Dados {v0} y {v1}.", "Dados {v0} y {v1}. {v2}{v2}",
                     "Dados {v2} y {v1}. {v0}", "Dados {v0} y {v1}. {v3}"):
        with pytest.raises(ProtectedUnitError):
            restore_objective(objective, response, objective.digest)


@pytest.mark.parametrize("label,target", [
    ("website", "https://example.org"), ("ftp://example.org", "ftp://example.org"),
    ("https://", "https://"), ("https://example.org/a b", "https://example.org/a b"),
    ("https://example.org/{x}", "https://example.org/{x}"),
])
def test_unsupported_literal_link(captured, label, target):
    document = prepare(captured)
    evidence = document.evidence
    first, *rest = evidence.blocks
    span = replace(first.spans[0], text=label, link_target=target)
    evidence = replace(evidence, blocks=(replace(first, spans=(span, *first.spans[1:])), *rest))
    with pytest.raises(ProtectedUnitError):
        reprepare(document, evidence)
