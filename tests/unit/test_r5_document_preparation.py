"""Complete synthetic capture and causal preparation negatives; no model or SDK."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import prepare_document, prepare_observed_document
from core.chunking.protected_unit import ProtectedUnitError, SelectedPiece, prepare_unit, prepare_block_unit
from infra.adapters.index_translate_unit import restore_objective
from infra.adapters.mineru_middle import EvidenceError
from tests.unit import test_r5_mineru_middle as capture_fixture
from tests.unit import test_r5_t2_effect as effect_fixture
from tests.unit.test_r5_document_reconstruction import confirmed_document  # noqa: F401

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
                            decisions=tuple(b.decision for b in document.blocks), problems=document.problems,
                            scientific_problems=document.scientific_problems)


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
        changes = {"style": {"styles": ("unknown",)}, "link": {"link_target": "https://example.org"},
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


@pytest.fixture
def document_measurements(captured, monkeypatch):
    document = prepare(captured)
    objectives = prep.prepare_document_objectives(document)
    # Synthetic inventory and token IDs, not a native tokenizer measurement.
    attrs = [4] * 248044 + [2] * 276
    vocab = json.dumps({"attrs": attrs, "eog_ids": [248044, 248046, 248063, 248064, 248065],
                        "n_vocab": len(attrs), "reserved_ids": list(range(248044, 248320))}).encode()
    monkeypatch.setattr(prep, "VOCABULARY_SHA256", prep.sha(vocab))
    measurements = []
    for index, obj in enumerate(objectives):
        prompt = ("<|im_start|>user\n" + obj.user_message
                  + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n").encode()
        ids = [*prep.PREFIX, 123 + index, *prep.SUFFIX]
        record = json.dumps({"prompt_sha256": prep.sha(prompt), "input_tokens": len(ids),
                             "token_ids": ids, "reserve": prep.RESERVE, "context": prep.CONTEXT,
                             "fits": True, "add_special": True, "parse_special": True,
                             "enable_thinking": False, "objective_digest": obj.digest,
                             "profile_digest": prep.profile_digest()}).encode()
        measurements.append((prompt, record, prep.sha(record)))
    return document, objectives, tuple(measurements), vocab


def test_document_requests_match_focal_bytes(document_measurements, monkeypatch):
    document, objectives, measurements, vocab = document_measurements
    expected = tuple(prep.prepare_request(obj, *measurement, vocab)
                     for obj, measurement in zip(objectives, measurements, strict=True))
    original = prep.admitted_vocabulary
    calls = []

    def counted(data):
        calls.append(data)
        return original(data)

    monkeypatch.setattr(prep, "admitted_vocabulary", counted)
    actual = prep.prepare_document_requests(document, measurements, vocab)
    assert len(actual) == len(objectives) == 3
    assert actual == expected
    assert tuple(r.digest for r in actual) == tuple(r.digest for r in expected)
    assert tuple(r.objective_digest for r in actual) == tuple(o.digest for o in objectives)
    assert calls == [vocab]


@pytest.mark.parametrize("mutation,reason", [
    ("omit", "document measurement coverage"),
    ("extra", "document measurement coverage"),
    ("reorder", "tokenization binding"),
    ("duplicate", "tokenization binding"),
    ("not_fit", "tokenization contract"),
    ("overflow", "IDs or budget"),
    ("bad_pin", "evidence identity"),
])
def test_document_requests_reject_incomplete_or_invalid_set(document_measurements, mutation, reason):
    document, _, measurements, vocab = document_measurements
    if mutation == "omit":
        measurements = measurements[:-1]
    elif mutation == "extra":
        measurements = (*measurements, measurements[-1])
    elif mutation == "reorder":
        measurements = (measurements[1], measurements[0], measurements[2])
    elif mutation == "duplicate":
        measurements = (*measurements[:-1], measurements[0])
    else:
        prompt, raw, pin = measurements[-1]
        if mutation == "bad_pin":
            pin = "0" * 64
        else:
            record = json.loads(raw)
            if mutation == "not_fit":
                record["fits"] = False
            else:
                record["token_ids"] = [*prep.PREFIX, *([123] * prep.CONTEXT), *prep.SUFFIX]
                record["input_tokens"] = len(record["token_ids"])
            raw = json.dumps(record).encode()
            pin = prep.sha(raw)
        measurements = (*measurements[:-1], (prompt, raw, pin))
    with pytest.raises(ProtectedUnitError, match=reason):
        prep.prepare_document_requests(document, measurements, vocab)


def test_document_requests_block_unresolved_before_vocabulary(captured, monkeypatch):
    captured[3]["problems"] = ["unresolved physical content"]
    document = prepare(captured)

    def unexpected(_data):
        pytest.fail("vocabulary must not be admitted for an unresolved document")

    monkeypatch.setattr(prep, "admitted_vocabulary", unexpected)
    with pytest.raises(ProtectedUnitError, match="unresolved document"):
        prep.prepare_document_requests(document, (), b"invalid")


def test_document_requests_reject_duplicate_objective(document_measurements):
    document, _, measurements, vocab = document_measurements
    # Exercise the consumer guard independently of the upstream coverage checks.
    duplicate = replace(document, blocks=(*document.blocks, document.blocks[0]))
    with pytest.raises(ProtectedUnitError, match="duplicate document objective"):
        prep.prepare_document_requests(duplicate, (*measurements, measurements[0]), vocab)


@pytest.fixture
def reserved_document(document_measurements, tmp_path, monkeypatch):
    document, objectives, measurements, vocab = document_measurements
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / effect.ROOT_NAME).mkdir()
    requests = prep.prepare_document_requests(document, measurements, vocab)
    reservations = []
    streams = []
    translations = ("Dados {v0} y {v1}, siga.", "Leyenda", "Conclusión")
    for request, objective, (prompt, _, _), text in zip(
            requests, objectives, measurements, translations, strict=True):
        mandate = json.dumps(effect.mandate_fields(request)).encode()
        pin = prep.sha(mandate)
        reservations.append((effect.reserve(request, mandate, pin), pin))
        streams.append(effect_fixture.stream((request, mandate, pin, prompt, objective), text))
    return document, objectives, measurements, vocab, tuple(reservations), tuple(streams)


def test_dispatch_document_then_confirm_after_closure(reserved_document, monkeypatch):
    document, objectives, measurements, vocab, reservations, streams = reserved_document
    calls, stops = [], []

    def fake(port, key, body, target, check, stop):
        index = len(calls)
        reservation, _ = reservations[index]
        assert (port, key, body, target) == (
            12345, "synthetic", reservation.request.body, reservation.directory / "transport.json")
        assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations)
        assert (reservation.directory / "STARTED.json").is_file()
        calls.append(body)
        target.write_bytes(streams[index])

    monkeypatch.setattr(effect, "send_once", fake)
    actual = effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                      "synthetic", lambda: None, lambda: stops.append(True))
    assert actual == tuple(prep.sha(raw) for raw in streams)
    assert calls == [r.request.body for r, _ in reservations]
    assert not stops
    assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations)
    # Synthetic closure, not evidence of a physical server or Job.
    restored = effect.confirm_document(document, measurements, vocab, reservations, actual,
                                       _synthetic_closure())
    assert restored == tuple(effect.recover(r.request, r.mandate, pin, prompt, objective)
                             for (r, pin), (prompt, _, _), objective in zip(
                                 reservations, measurements, objectives, strict=True))
    assert all((r.directory / "receipt.json").is_file() for r, _ in reservations)
    assert [s.text for s in restored[0].spans if s.kind == "math"] == ["x^2", "x^2"]
    assert restored[1].spans[0].text == "Leyenda"
    assert restored[2].spans[0].text == "Conclusión"
    with pytest.raises(ProtectedUnitError, match="already entered"):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", lambda: None, lambda: stops.append(True))
    assert len(calls) == 3 and stops == [True]


@pytest.mark.parametrize("mutation,reason", [
    ("omit", "reservation coverage"),
    ("reorder", "reservation binding"),
    ("duplicate", "reservation binding"),
    ("last_pin", "mandate pin"),
    ("last_entered", "already entered"),
    ("last_transport", "effect artifacts"),
])
def test_dispatch_document_preflights_all_reservations(reserved_document, monkeypatch, mutation, reason):
    document, _, measurements, vocab, reservations, _ = reserved_document
    if mutation == "omit":
        reservations = reservations[:-1]
    elif mutation == "reorder":
        reservations = (reservations[1], reservations[0], reservations[2])
    elif mutation == "duplicate":
        reservations = (*reservations[:-1], reservations[0])
    elif mutation == "last_pin":
        reservations = (*reservations[:-1], (reservations[-1][0], "0" * 64))
    elif mutation == "last_entered":
        (reservations[-1][0].directory / "ENTRY.json").write_bytes(b"partial entry")
    else:
        (reservations[-1][0].directory / "transport.json").write_bytes(b"partial response")
    calls, stops = [], []
    monkeypatch.setattr(effect, "send_once", lambda *args: calls.append(args[2]))
    with pytest.raises(ProtectedUnitError, match=reason):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", lambda: None, lambda: stops.append(True))
    assert not calls and stops == [True]
    assert not (reservations[0][0].directory / "STARTED.json").exists()


@pytest.mark.parametrize("failure", ["transport", "response", "guard"])
def test_document_dispatch_stops_without_replay(reserved_document, monkeypatch, failure):
    document, _, measurements, vocab, reservations, streams = reserved_document
    calls, stops = [], []

    def fake(port, key, body, target, check, stop):
        index = len(calls)
        calls.append(body)
        if index == 1 and failure == "transport":
            target.write_bytes(b"partial")
            stop()
            raise RuntimeError("transport failure")
        target.write_bytes(b"invalid stream\n" if index == 1 and failure == "response" else streams[index])

    def check():
        if failure == "guard" and len(calls) == 2:
            raise RuntimeError("guard failure")

    monkeypatch.setattr(effect, "send_once", fake)
    with pytest.raises((ValueError, RuntimeError)):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", check, lambda: stops.append(True))
    assert calls == [r.request.body for r, _ in reservations[:2]]
    assert stops == [True]
    assert all((r.directory / "transport.json").is_file() for r, _ in reservations[:2])
    assert not (reservations[-1][0].directory / "ENTRY.json").exists()
    assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations)
    with pytest.raises(ProtectedUnitError, match="already entered"):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", lambda: None, lambda: stops.append(True))
    assert len(calls) == 2


def test_dispatch_document_blocks_unresolved(reserved_document, monkeypatch):
    document, _, measurements, vocab, reservations, _ = reserved_document
    document = replace(document, problems=("unresolved physical content",))
    calls, stops = [], []
    monkeypatch.setattr(effect, "send_once", lambda *args: calls.append(args[2]))
    with pytest.raises(ProtectedUnitError, match="unresolved document"):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", lambda: None, lambda: stops.append(True))
    assert not calls and stops == [True]
    assert all(not (r.directory / "ENTRY.json").exists() for r, _ in reservations)


def _synthetic_closure():
    return {"worker_returncode": 0, "active_processes_at_return": 0,
            "active_processes_before_close": 0, "server_stopped": True,
            "job_closed": True, "errors": []}


def _observe_document(reserved_document, monkeypatch, *, marker_loss=False, selection=None):
    document, objectives, measurements, vocab, reservations, streams = reserved_document
    if marker_loss:
        r, pin = reservations[0]
        streams = (effect_fixture.stream((r.request, r.mandate, pin, measurements[0][0], objectives[0]),
                                         "Traducción sin marcadores."), *streams[1:])
    calls = []

    def fake(port, key, body, target, check, stop):
        target.write_bytes(streams[len(calls)])
        calls.append(body)

    monkeypatch.setattr(effect, "send_once", fake)
    observed = effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                        "synthetic", lambda: None, lambda: None, selection=selection)
    return observed, calls


@pytest.mark.parametrize("mutation,reason", [
    ("last_digest", "supervision closure"),
    ("missing_digest", "observation coverage"),
    ("job_alive", "document supervision closure"),
    ("boolean_returncode", "document supervision closure"),
    ("last_stream", "supervision closure"),
    ("last_receipt", "receipt already exists"),
])
def test_confirm_document_preflights_entire_set(reserved_document, monkeypatch, mutation, reason):
    document, _, measurements, vocab, reservations, _ = reserved_document
    observed, calls = _observe_document(reserved_document, monkeypatch)
    closure = _synthetic_closure()
    last = reservations[-1][0].directory
    if mutation == "last_digest":
        observed = (*observed[:-1], "0" * 64)
    elif mutation == "missing_digest":
        observed = observed[:-1]
    elif mutation == "job_alive":
        closure["job_closed"] = False
    elif mutation == "boolean_returncode":
        closure["worker_returncode"] = False
    elif mutation == "last_stream":
        (last / "transport.json").write_bytes(b"changed")
    else:
        (last / "receipt.json").write_bytes(b"existing receipt")
    with pytest.raises(ProtectedUnitError, match=reason):
        effect.confirm_document(document, measurements, vocab, reservations, observed, closure)
    assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations[:-1])
    if mutation == "last_receipt":
        assert (last / "receipt.json").read_bytes() == b"existing receipt"
    else:
        assert not (last / "receipt.json").exists()
    assert len(calls) == 3


def test_confirm_document_preserves_receipts_on_marker_loss(reserved_document, monkeypatch):
    document, _, measurements, vocab, reservations, _ = reserved_document
    observed, calls = _observe_document(reserved_document, monkeypatch, marker_loss=True)
    with pytest.raises(ProtectedUnitError):
        effect.confirm_document(document, measurements, vocab, reservations, observed, _synthetic_closure())
    for reservation, _ in reservations:
        receipt = json.loads((reservation.directory / "receipt.json").read_bytes())
        assert receipt["state"] == "RESPONSE_CONFIRMED"
        assert receipt["scientific_admission"] == "NOT_EVALUATED"
    with pytest.raises(ProtectedUnitError, match="already entered"):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", lambda: None, lambda: None)
    assert len(calls) == 3


def test_confirm_document_keeps_confirmed_prefix_on_write_failure(reserved_document, monkeypatch):
    document, _, measurements, vocab, reservations, _ = reserved_document
    observed, calls = _observe_document(reserved_document, monkeypatch)
    original = effect._write_receipt

    def fail_second(path, data):
        if path == reservations[1][0].directory / "receipt.json":
            raise OSError("synthetic receipt write failure")
        original(path, data)

    monkeypatch.setattr(effect, "_write_receipt", fail_second)
    with pytest.raises(OSError, match="receipt write failure"):
        effect.confirm_document(document, measurements, vocab, reservations, observed, _synthetic_closure())
    assert (reservations[0][0].directory / "receipt.json").is_file()
    assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations[1:])
    with pytest.raises(ProtectedUnitError, match="already entered"):
        effect.dispatch_document(document, measurements, vocab, reservations, 12345,
                                 "synthetic", lambda: None, lambda: None)
    assert len(calls) == 3


def test_v2_scientific_findings_do_not_block_native_coverage(captured):
    ref = captured[3]
    ref["contract"] = prep.DOCUMENT_REFERENCE_V2
    ref["scientific_problems"] = ["observed recognition defect", "physical content absent from native"]
    document = prepare(captured)
    assert document.scientific_problems == tuple(ref["scientific_problems"])
    assert not document.problems
    assert len(prep.prepare_document_objectives(document)) == 3
    assert reprepare(document, document.evidence).scientific_problems == document.scientific_problems


@pytest.mark.parametrize("mechanical", ["problem", "unresolved"])
def test_v2_mechanical_block_survives_scientific_findings(captured, mechanical):
    ref = captured[3]
    ref["contract"] = prep.DOCUMENT_REFERENCE_V2
    ref["scientific_problems"] = ["known source defect"]
    if mechanical == "problem":
        ref["problems"] = ["unsupported mechanical content"]
    else:
        ref["decisions"][2]["action"] = "unresolved"
    document = prepare(captured)
    with pytest.raises(ProtectedUnitError, match="unresolved document"):
        prep.prepare_document_objectives(document)


@pytest.mark.parametrize("mutation", ["v1_extra", "v2_missing", "string", "null", "blank", "number"])
def test_scientific_reference_schema(captured, mutation):
    ref = captured[3]
    if mutation != "v1_extra":
        ref["contract"] = prep.DOCUMENT_REFERENCE_V2
    if mutation != "v2_missing":
        ref["scientific_problems"] = {
            "v1_extra": [], "string": "defect", "null": None, "blank": [" "], "number": [1],
        }[mutation]
    with pytest.raises(ProtectedUnitError):
        prepare(captured)


def test_native_subscript_occurrence_mixed_with_math(captured):
    document = prepare(captured)
    evidence = document.evidence
    first, *rest = evidence.blocks
    subscript = replace(first.spans[0], locator=first.locator + "/subscript",
                        text="U", styles=("subscript",))
    first = replace(first, spans=(*first.spans[:2], subscript, *first.spans[2:]))
    evidence = replace(evidence, blocks=(first, *rest))
    prepared = reprepare(document, evidence)
    objective = prep.prepare_document_objectives(prepared)[0]
    assert "Given {v0}{v1} and {v2}, proceed." in objective.user_message
    restored = restore_objective(objective, "Dados {v0}{v1} y {v2}, siga.", objective.digest)
    assert [(s.kind, s.text, s.locator, s.occurrence) for s in restored.spans if s.occurrence is not None] == [
        ("math", "x^2", first.spans[1].locator, 0),
        ("subscript", "U", subscript.locator, 1),
        ("math", "x^2", first.spans[4].locator, 2),
    ]
    for response in ("Dados {v0} y {v2}.", "Dados {v0}{v1}{v1} y {v2}.",
                     "Dados {v1}{v0} y {v2}."):
        with pytest.raises(ProtectedUnitError):
            restore_objective(objective, response, objective.digest)
    selection = tuple(SelectedPiece(s.locator, 0, len(s.text), s.text) for s in first.spans)
    with pytest.raises(ProtectedUnitError, match="unsupported style"):
        prepare_unit(evidence, source_sha256=evidence.source.sha256, native_sha256=evidence.native.sha256,
                     reference_sha256=document.reference_sha256, block_locator=first.locator,
                     selection=selection)


@pytest.mark.parametrize("mutation", ["conflict", "duplicate", "unknown", "strike", "link", "math", "blank", "correction", "partial"])
@pytest.mark.parametrize("script", ["subscript", "superscript"])
def test_unsupported_script(captured, mutation, script):
    document = prepare(captured)
    first = document.evidence.blocks[0]
    span = replace(first.spans[0], text="UV", styles=(script,))
    if mutation == "conflict":
        span = replace(span, styles=("bold", "subscript", "superscript"))
    elif mutation in ("duplicate", "unknown", "strike"):
        extra = {"duplicate": script, "unknown": "shadow", "strike": "strikethrough"}
        span = replace(span, styles=(script, extra[mutation]))
    elif mutation == "link":
        span = replace(span, link_target="https://example.org")
    elif mutation == "math":
        span = replace(span, kind="math")
    elif mutation == "blank":
        span = replace(span, text=" ")
    first = replace(first, spans=(span, *first.spans[1:]))
    selected = SelectedPiece(span.locator, 0, len(span.text), span.text)
    if mutation == "correction":
        selected = replace(selected, adjudicated="X")
    elif mutation == "partial":
        selected = replace(selected, end=1, adjudicated="U")
    selection = (selected, *(SelectedPiece(s.locator, 0, len(s.text), s.text) for s in first.spans[1:]))
    with pytest.raises(ProtectedUnitError):
        prepare_block_unit(first, source_sha256=document.evidence.source.sha256,
                           native_sha256=document.evidence.native.sha256,
                           reference_sha256=document.reference_sha256, selection=selection,
                           require_math=False, allow_literal_links=True, allow_literal_subscripts=True,
                           allow_inline_styles=True)


def _prepare_observed(captured, **changes):
    case, source, aggregate, ref = captured
    pins = {"expected_receipt_sha256": ref["receipt_sha256"],
            "expected_aggregate_sha256": ref["aggregate_sha256"]}
    pins.update(changes)
    return prep.prepare_capture_document(case, source, aggregate, **pins)


def test_observed_capture_consumes_all_blocks_without_manual_reference(captured):
    historical = prepare(captured)
    # The manual decisions/reference are deliberately absent from the new call.
    captured[3]["decisions"] = []
    captured[3]["reference"] = {}
    observed = _prepare_observed(captured, scientific_problems=("known source finding",))
    assert observed.evidence == historical.evidence
    assert observed == _prepare_observed(captured, scientific_problems=("known source finding",))
    assert observed.reference_sha256 != historical.reference_sha256
    assert observed.scientific_problems == ("known source finding",)
    assert tuple(b.decision.action for b in observed.blocks) == (
        "translate", "group", "translate", "preserve", "translate", "preserve")
    assert tuple(b.decision.locator for b in observed.blocks) == tuple(b.locator for b in observed.evidence.blocks)
    assert observed.evidence.assets == historical.evidence.assets
    actual = prep.prepare_document_objectives(observed)
    previous = prep.prepare_document_objectives(historical)
    assert len(actual) == len(previous) == 3
    assert tuple(o.user_message for o in actual) == tuple(o.user_message for o in previous)
    assert all(a.digest != b.digest for a, b in zip(actual, previous, strict=True))
    with pytest.raises(ProtectedUnitError, match="objective identity"):
        restore_objective(actual[0], "Dados {v0} y {v1}, siga.", previous[0].digest)
    restored = restore_objective(actual[0], "Dados {v0} y {v1}, siga.", actual[0].digest)
    assert [s.text for s in restored.spans if s.kind == "math"] == ["x^2", "x^2"]
    assert restored.scientific_admission == "NOT_EVALUATED"


@pytest.mark.parametrize("field", ["expected_receipt_sha256", "expected_aggregate_sha256"])
def test_observed_capture_requires_independent_pins(captured, field):
    with pytest.raises(ValueError, match="requires both capture pins"):
        _prepare_observed(captured, **{field: None})
    with pytest.raises(EvidenceError, match="identity mismatch"):
        _prepare_observed(captured, **{field: "0" * 64})


@pytest.mark.parametrize("kind", ["reference", "reference_pin", "both"])
def test_observed_capture_rejects_mixed_inputs(captured, kind):
    raw = json.dumps(captured[3]).encode()
    changes = {}
    if kind in ("reference", "both"):
        changes["reference_json"] = raw
    if kind in ("reference_pin", "both"):
        changes["expected_reference_sha256"] = prep.sha(raw)
    with pytest.raises(ValueError, match="mixed preparation inputs"):
        _prepare_observed(captured, **changes)


def test_common_preparation_independent_of_producer(captured):
    original = _prepare_observed(captured)
    # Synthetic second producer, not a supported extractor/profile.
    evidence = replace(original.evidence, profile="synthetic alternate producer")
    other = prepare_observed_document(evidence)
    assert tuple(b.decision for b in other.blocks) == tuple(b.decision for b in original.blocks)
    assert other.reference_sha256 != original.reference_sha256
    assert other.evidence is evidence
    assert tuple(o.user_message for o in prep.prepare_document_objectives(other)) == tuple(
        o.user_message for o in prep.prepare_document_objectives(original))


def test_observed_continuation_is_not_automatically_adjudicated(captured):
    evidence = _prepare_observed(captured).evidence
    first, *rest = evidence.blocks
    evidence = replace(evidence, blocks=(replace(first, reported_continuation=True), *rest))
    document = prepare_observed_document(evidence)
    assert document.blocks[0].decision.action == "unresolved"
    assert document.blocks[0].unit is None and document.evidence is evidence
    with pytest.raises(ProtectedUnitError, match="unresolved document"):
        prep.prepare_document_objectives(document)


@pytest.mark.parametrize("kind", ["style", "orphan", "missing_asset"])
def test_observed_preparation_keeps_existing_guards(captured, kind):
    evidence = _prepare_observed(captured).evidence
    if kind == "style":
        first, *rest = evidence.blocks
        span = replace(first.spans[0], styles=("unknown",))
        evidence = replace(evidence, blocks=(replace(first, spans=(span, *first.spans[1:])), *rest))
    elif kind == "orphan":
        blocks = list(evidence.blocks)
        blocks[2] = replace(blocks[2], parent="/missing")
        evidence = replace(evidence, blocks=tuple(blocks))
    else:
        evidence = replace(evidence, assets=())
    with pytest.raises(ValueError):
        prepare_observed_document(evidence)

def test_application_consumes_another_producers_opaque_locators(captured):
    from apps.document_extraction import extract_and_prepare
    from core.extraction.document_evidence import EvidenceBlob

    original = _prepare_observed(captured)
    evidence = original.evidence
    locators = {block.locator: f"block:{i}" for i, block in enumerate(evidence.blocks)}
    blocks = tuple(replace(
        block, locator=locators[block.locator],
        parent=locators[block.parent] if block.parent is not None else None,
        spans=tuple(replace(span, locator=f"{locators[block.locator]}:span:{i}")
                    for i, span in enumerate(block.spans)),
    ) for block in evidence.blocks)
    native = b"synthetic alternate native serialization"
    alternate = replace(evidence, profile="synthetic-alternate",
                        native=EvidenceBlob(prep.sha(native), native),
                        blocks=blocks)
    calls = []

    def producer(data):
        calls.append(data)
        return alternate

    result = extract_and_prepare(captured[1], producer, expected_profile="synthetic-alternate",
                                 scientific_problems=("known source finding",))
    assert calls == [captured[1]]
    assert result.evidence is alternate
    assert result.reference_sha256 != original.reference_sha256
    assert result.scientific_problems == ("known source finding",)
    assert result.evidence.assets == original.evidence.assets
    assert result.evidence.blocks[2].parent == result.evidence.blocks[1].locator
    assert tuple(b.decision.action for b in result.blocks) == tuple(
        b.decision.action for b in original.blocks)
    assert tuple(o.user_message for o in prep.prepare_document_objectives(result)) == tuple(
        o.user_message for o in prep.prepare_document_objectives(original))


@pytest.mark.parametrize("kind,reason", [
    ("profile", "profile mismatch"), ("source", "source identity"),
    ("source_digest", "source identity"), ("native", "evidence digest"),
    ("receipt", "evidence digest"), ("materialized", "evidence digest"),
    ("asset", "evidence digest"),
])
def test_application_rejects_unbound_or_corrupted_evidence(captured, kind, reason):
    from apps.document_extraction import extract_and_prepare

    evidence = _prepare_observed(captured).evidence
    if kind == "profile":
        evidence = replace(evidence, profile="wrong-profile")
    elif kind == "source":
        evidence = replace(evidence, source=replace(evidence.source, data=b"other PDF"))
    elif kind == "source_digest":
        evidence = replace(evidence, source=replace(evidence.source, sha256="0" * 64))
    elif kind == "asset":
        asset = evidence.assets[0]
        evidence = replace(evidence, assets=(replace(
            asset, evidence=replace(asset.evidence, data=b"corrupt asset")), *evidence.assets[1:]))
    else:
        evidence = replace(evidence, **{kind: replace(getattr(evidence, kind), sha256="0" * 64)})
    calls = []

    def producer(data):
        calls.append(data)
        return evidence

    with pytest.raises(ValueError, match=reason):
        extract_and_prepare(captured[1], producer, expected_profile="mineru-basic-medium-txt")
    assert calls == [captured[1]]


@pytest.mark.parametrize("source,profile", [(b"", "synthetic"), (b"PDF", ""), (b"PDF", " ")])
def test_application_rejects_missing_explicit_selection_before_effect(source, profile):
    from apps.document_extraction import extract_and_prepare

    def unexpected(_source):
        pytest.fail("producer must not be called")

    with pytest.raises(ValueError, match="explicit source and extraction profile"):
        extract_and_prepare(source, unexpected, expected_profile=profile)


def test_application_producer_failure_is_not_retried():
    from apps.document_extraction import extract_and_prepare

    calls = []

    def failed(data):
        calls.append(data)
        raise RuntimeError("provider failed")

    with pytest.raises(RuntimeError, match="provider failed"):
        extract_and_prepare(b"source", failed, expected_profile="synthetic")
    assert calls == [b"source"]


def test_measure_observed_document_then_admit_requests(captured, document_measurements):
    historical, _, _, vocab = document_measurements
    observed = _prepare_observed(captured)
    calls, saved = [], []

    def tokenize(prompt):
        calls.append(prompt)
        return [*prep.PREFIX, 123, *prep.SUFFIX]

    measured = prep.measure_document(observed, vocab, tokenize, lambda *row: saved.append(row))
    assert len(measured) == len(calls) == len(saved) == 3
    assert saved == [(i, *m) for i, m in enumerate(measured, 1)]
    assert tuple(calls) == tuple(m[0] for m in measured)
    requests = prep.prepare_document_requests(observed, measured, vocab)
    objectives = prep.prepare_document_objectives(observed)
    assert requests == tuple(prep.prepare_request(o, *m, vocab)
                             for o, m in zip(objectives, measured, strict=True))
    old = prep.measure_document(historical, vocab, tokenize, lambda *row: None)
    assert tuple(m[0] for m in old) == tuple(m[0] for m in measured)
    assert all(a[2] != b[2] for a, b in zip(old, measured, strict=True))
    with pytest.raises(ProtectedUnitError, match="tokenization binding"):
        prep.prepare_document_requests(observed, old, vocab)


@pytest.mark.parametrize("kind", ["unresolved", "duplicate", "vocabulary"])
def test_measurement_admits_document_before_tokenizer(document_measurements, kind):
    document, _, _, vocab = document_measurements
    if kind == "unresolved":
        document = replace(document, problems=("unresolved",))
    elif kind == "duplicate":
        document = replace(document, blocks=(*document.blocks, document.blocks[0]))
    else:
        vocab += b" "

    def unexpected(*args):
        pytest.fail("measurement must not begin")

    with pytest.raises(ProtectedUnitError):
        prep.measure_document(document, vocab, unexpected, unexpected)


@pytest.mark.parametrize("kind", ["reserved", "overflow", "invalid_type", "native", "sink"])
def test_measurement_stops_without_returning_partial_batch(document_measurements, kind):
    document, _, _, vocab = document_measurements
    calls, saved = [], []

    def tokenize(prompt):
        calls.append(prompt)
        if len(calls) == 2:
            if kind == "native":
                raise RuntimeError("native failure")
            if kind == "reserved":
                return [*prep.PREFIX, 248319, *prep.SUFFIX]
            if kind == "overflow":
                return [*prep.PREFIX, *([123] * 2048), *prep.SUFFIX]
            if kind == "invalid_type":
                return (1, 2)
        return [*prep.PREFIX, 123, *prep.SUFFIX]

    def sink(*row):
        if kind == "sink" and row[0] == 2:
            raise RuntimeError("custody failure")
        saved.append(row)

    with pytest.raises((ValueError, RuntimeError)):
        prep.measure_document(document, vocab, tokenize, sink)
    assert len(calls) == 2 and len(saved) == 1


@pytest.mark.parametrize("failure", [None, "props", "stops", "prompt", "tokens", "bool", "sink", "dispatch"])
def test_live_verification_precedes_all_completion(reserved_document, monkeypatch, failure):
    from apps.lab import r5_t2_session as session
    from infra.adapters import index_translate_runtime as runtime
    document, objectives, measurements, vocab, reservations, streams = reserved_document
    model = Path(effect._model())
    template = "synthetic native template"
    monkeypatch.setattr(runtime, "TEMPLATE_SHA256", prep.sha(template.encode()))
    calls, saved, sent, stops = [], [], [], []
    props = {"default_generation_settings": {"n_ctx": 4096, "params": {"speculative.types": "none"}},
             "total_slots": 1, "build_info": "b12024-ddf48f85c", "model_ftype": "Q8_0",
             "model_path": str(model), "chat_template": template, "eos_token": "<|endoftext|>",
             "modalities": {"vision": False, "video": False, "audio": False}}

    def request(port, key, path, body):
        assert port == 12345 and key == "synthetic"
        calls.append(path)
        index = min((len(calls) - 1) // 5, 2)
        last = index == 2
        if path == "/props":
            return 200, {**props, "total_slots": 2} if last and failure == "props" else props
        if path == "/apply-template":
            assert body == {"messages": [{"role": "user", "content": objectives[index].user_message}]}
            return 200, {"prompt": measurements[index][0].decode() + (" " if last and failure == "prompt" else "")}
        if not body["add_special"]:
            token = {"<|im_end|>": 248046, "<|endoftext|>": 248044}[body["content"]]
            return 200, {"tokens": [0 if last and failure == "stops" else token]}
        assert body["content"].encode() == measurements[index][0]
        ids = json.loads(measurements[index][1])["token_ids"]
        if last and failure == "tokens":
            ids[3] += 1
        if last and failure == "bool":
            ids[3] = True
        return 200, {"tokens": ids}

    def sink(i, raw, pin):
        assert prep.sha(raw) == pin
        assert json.loads(raw)["objective"] == objectives[i-1].digest
        if i == 3 and failure == "sink":
            raise RuntimeError("custody failure")
        saved.append(raw)

    def fake_send(port, key, body, target, check, stop):
        assert len(saved) == 3 and len(calls) == 15
        if failure == "dispatch":
            stop()
            raise RuntimeError("send failed")
        target.write_bytes(streams[len(sent)])
        sent.append(body)

    monkeypatch.setattr(runtime, "request", request)
    monkeypatch.setattr(effect, "send_once", fake_send)
    args = (document, measurements, vocab, reservations, model, 12345, "synthetic",
            lambda: None, lambda: stops.append(1), sink)
    if failure is None:
        assert session.dispatch_verified_document(*args) == tuple(prep.sha(s) for s in streams)
        assert len(sent) == 3 and stops == []
    else:
        with pytest.raises((RuntimeError, ProtectedUnitError)):
            session.dispatch_verified_document(*args)
        assert stops == [1] and not sent
        if failure != "dispatch":
            assert all(not (r.directory / "STARTED.json").exists() for r, _ in reservations)
    assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations)


@pytest.mark.parametrize("failure", [None, "pin", "binding", "props", "stop", "prompt",
                                     "ids", "request", "order", "coverage", "duplicate_key"])
def test_replay_live_observations_without_request(reserved_document, monkeypatch, failure):
    from apps.lab import r5_t2_session as session
    from infra.adapters import index_translate_runtime as runtime
    document, objectives, measurements, vocab, reservations, _ = reserved_document
    model = Path(effect._model())
    template = "synthetic replay template"
    monkeypatch.setattr(runtime, "TEMPLATE_SHA256", prep.sha(template.encode()))
    props = {"default_generation_settings": {"n_ctx": 4096, "params": {"speculative.types": "none"}},
             "total_slots": 1, "build_info": "b12024-ddf48f85c", "model_ftype": "Q8_0",
             "model_path": str(model), "chat_template": template, "eos_token": "<|endoftext|>",
             "modalities": {"vision": False, "video": False, "audio": False}}
    rows = []
    for objective, (prompt, _, pin), (reservation, _) in zip(objectives, measurements, reservations, strict=True):
        ids = json.loads(reservation.request.body)["prompt"]

        def get(path, body):
            if path == "/props":
                return props
            if path == "/apply-template":
                return {"prompt": prompt.decode()}
            if body["add_special"]:
                return {"tokens": ids}
            return {"tokens": [{"<|im_end|>": 248046, "<|endoftext|>": 248044}[body["content"]]]}

        observed = runtime.inspect_objective(model, objective.user_message, prompt, ids, get)
        raw = session._observation_bytes(objective.digest, reservation.request, prompt, pin, observed)
        rows.append((raw, prep.sha(raw)))

    if failure == "pin":
        rows[-1] = (rows[-1][0], "0" * 64)
    elif failure == "order":
        rows[0], rows[1] = rows[1], rows[0]
    elif failure == "coverage":
        rows.pop()
    elif failure == "duplicate_key":
        raw = rows[-1][0][:-1] + b', "objective": "duplicate"}'
        rows[-1] = (raw, prep.sha(raw))
    elif failure is not None:
        record = json.loads(rows[-1][0])
        if failure == "binding":
            record["candidate"] = "0" * 64
        elif failure == "props":
            record["props"]["total_slots"] = 2
        elif failure == "stop":
            record["stops"][0]["response"]["tokens"] = [0]
        elif failure == "prompt":
            record["tokenize_request"]["content"] += " "
        elif failure == "ids":
            record["tokens"][3] += 1
        elif failure == "request":
            record["template_request"]["messages"][0]["role"] = "system"
        raw = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False).encode()
        rows[-1] = (raw, prep.sha(raw))

    monkeypatch.setattr(runtime, "request", lambda *a: pytest.fail("replay must not call server"))
    monkeypatch.setattr(effect, "send_once", lambda *a: pytest.fail("replay must not send"))
    args = (document, measurements, vocab, model, tuple(rows))
    if failure is None:
        assert session.verify_observations(*args) is None
    else:
        with pytest.raises((RuntimeError, ProtectedUnitError)):
            session.verify_observations(*args)
    assert all(not (r.directory / "STARTED.json").exists() for r, _ in reservations)
    assert all(not (r.directory / "receipt.json").exists() for r, _ in reservations)


@pytest.fixture
def configured_translation(document_measurements, tmp_path, monkeypatch):
    from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
    from infra.adapters.index_translate_runtime import IndexTranslateResources
    document, objectives, measurements, vocab = document_measurements
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / effect.ROOT_NAME).mkdir()
    requests = prep.prepare_document_requests(document, measurements, vocab)
    mandates = tuple((raw, prep.sha(raw)) for raw in
                     (json.dumps(effect.mandate_fields(r)).encode() for r in requests))
    resources = IndexTranslateResources(tmp_path, Path(effect._model()), tmp_path / "manifest.json")
    config = DocumentTranslationConfiguration(TranslationProviderId.INDEX_TRANSLATE,
                                              prep.profile_digest(), resources)
    return document, objectives, measurements, vocab, requests, mandates, config


@pytest.mark.parametrize("failure", [None, "coverage", "order", "identity", "duplicate", "incomplete"])
def test_common_translation_boundary(configured_translation, failure):
    from apps.document_translation import translate_document
    document, objectives, _, _, _, _, _ = configured_translation
    restored = tuple(restore_objective(o, text, o.digest) for o, text in
                     zip(objectives, ("Dados {v0} y {v1}, siga.", "Leyenda", "Conclusión"), strict=True))
    calls = []
    if failure == "coverage":
        restored = restored[:-1]
    elif failure == "order":
        restored = restored[::-1]
    elif failure == "identity":
        restored = (*restored[:-1], replace(restored[-1], objective_digest="invalid"))
    elif failure == "duplicate":
        restored = (*restored[:-1], replace(restored[-1], objective_digest=restored[0].objective_digest))
    elif failure == "incomplete":
        document = replace(document, problems=("unresolved",))

    def producer(prepared):
        assert prepared is document
        calls.append(1)
        return restored

    if failure is None:
        assert translate_document(document, producer) == restored
    else:
        with pytest.raises(ProtectedUnitError):
            translate_document(document, producer)
    assert calls == ([] if failure == "incomplete" else [1])


@pytest.mark.parametrize("failure", ["provider", "profile", "mandate", "existing", "coverage", "model"])
def test_configured_translation_rejects_before_supervision(configured_translation, failure):
    from apps.bootstrap.translation_factory import translate_configured_document
    document, _, measurements, vocab, requests, mandates, config = configured_translation
    if failure == "provider":
        config = replace(config, provider_id="unknown")
    elif failure == "profile":
        config = replace(config, profile="0" * 64)
    elif failure == "mandate":
        mandates = (*mandates[:-1], (mandates[-1][0], "0" * 64))
    elif failure == "existing":
        effect.reserve(requests[-1], *mandates[-1])
    elif failure == "coverage":
        mandates = mandates[:-1]
    elif failure == "model":
        config = replace(config, resources=replace(config.resources, model=config.resources.binroot / "other.gguf"))
    with pytest.raises(ValueError):
        translate_configured_document(config, document, measurements, vocab, mandates,
                                      lambda *a: pytest.fail("must not supervise"))
    assert all(not effect._location(r).exists() for r in requests[:-1])
    assert effect._location(requests[-1]).exists() is (failure == "existing")


@pytest.mark.parametrize("failure", [None, "closure", "observation", "supervisor"])
def test_configured_translation_uses_existing_confirmation(configured_translation, monkeypatch, failure):
    from apps.bootstrap.translation_factory import translate_configured_document
    from apps.lab import r5_t2_session as session
    from infra.adapters import index_translate_runtime as runtime
    document, objectives, measurements, vocab, requests, mandates, config = configured_translation
    template = "synthetic configured template"
    monkeypatch.setattr(runtime, "TEMPLATE_SHA256", prep.sha(template.encode()))
    props = {"default_generation_settings": {"n_ctx": 4096, "params": {"speculative.types": "none"}},
             "total_slots": 1, "build_info": "b12024-ddf48f85c", "model_ftype": "Q8_0",
             "model_path": str(config.resources.model), "chat_template": template, "eos_token": "<|endoftext|>",
             "modalities": {"vision": False, "video": False, "audio": False}}
    calls, sends = [], []
    streams = tuple(effect_fixture.stream((r, mandate, pin, prompt, o), text)
                    for r, (mandate, pin), (prompt, _, _), o, text in
                    zip(requests, mandates, measurements, objectives,
                        ("Dados {v0} y {v1}, siga.", "Leyenda", "Conclusión"), strict=True))

    def send(port, key, body, target, check, stop):
        target.write_bytes(streams[len(sends)])
        sends.append(body)

    def supervise(resources, prepared, measured, inventory, reservations):
        assert (resources, prepared, measured, inventory) == (config.resources, document, measurements, vocab)
        calls.append(1)
        assert all(r.directory.is_dir() for r, _ in reservations)
        if failure == "supervisor":
            raise RuntimeError("synthetic supervisor failure")
        rows = []
        for objective, request, (prompt, _, pin) in zip(objectives, requests, measurements, strict=True):
            ids = json.loads(request.body)["prompt"]

            def get(path, body):
                if path == "/props":
                    return props
                if path == "/apply-template":
                    return {"prompt": prompt.decode()}
                if body["add_special"]:
                    return {"tokens": ids}
                return {"tokens": [{"<|im_end|>": 248046, "<|endoftext|>": 248044}[body["content"]]]}

            observation = runtime.inspect_objective(resources.model, objective.user_message, prompt, ids, get)
            raw = session._observation_bytes(objective.digest, request, prompt, pin, observation)
            rows.append((raw, prep.sha(raw)))
        observed = effect.dispatch_document(document, measurements, vocab, reservations,
                                           12345, "synthetic", lambda: None, lambda: None)
        closure = _synthetic_closure()
        if failure == "closure":
            closure["active_processes_before_close"] = 1
        elif failure == "observation":
            rows[-1] = (rows[-1][0], "0" * 64)
        return tuple(rows), observed, closure

    monkeypatch.setattr(effect, "send_once", send)
    args = (config, document, measurements, vocab, mandates, supervise)
    if failure is None:
        restored = translate_configured_document(*args)
        assert all((effect._location(r) / "receipt.json").is_file() for r in requests)
        assert effect.recover_document(document, measurements, vocab, mandates) == restored
    else:
        with pytest.raises((RuntimeError, ProtectedUnitError)):
            translate_configured_document(*args)
        assert all(not (effect._location(r) / "receipt.json").exists() for r in requests)
    with pytest.raises(ProtectedUnitError, match="already reserved"):
        translate_configured_document(*args)
    assert calls == [1]
    assert len(sends) == (0 if failure == "supervisor" else 3)


def test_observed_snapshot_roundtrip(captured):
    from apps.lab import r5_t2_snapshot as snapshot
    document = _prepare_observed(captured, scientific_problems=("known source finding",))
    raw, pin = snapshot.encode_document(document)
    restored = snapshot.decode_document(raw, pin)
    assert restored == document
    assert prep.prepare_document_objectives(restored) == prep.prepare_document_objectives(document)
    assert snapshot.encode_document(restored) == (raw, pin)


def test_snapshot_rejects_historical_reference(captured):
    from apps.lab import r5_t2_snapshot as snapshot
    with pytest.raises(ProtectedUnitError, match="observed preparation"):
        snapshot.encode_document(prepare(captured))


@pytest.mark.parametrize("failure", ["pin", "plan", "blob", "schema", "metadata", "duplicate", "size"])
def test_snapshot_rejects_changed_transfer(captured, monkeypatch, failure):
    from apps.lab import r5_t2_snapshot as snapshot
    raw, pin = snapshot.encode_document(_prepare_observed(captured))
    if failure == "pin":
        pin = "0" * 64
    elif failure == "size":
        monkeypatch.setattr(snapshot, "MAX_SNAPSHOT_BYTES", len(raw) - 1)
    elif failure == "duplicate":
        raw = raw[:-1] + b', "plan": "duplicate"}'
        pin = prep.sha(raw)
    else:
        row = json.loads(raw)
        if failure == "plan":
            row["plan"] = "0" * 64
        elif failure == "blob":
            row["evidence"]["source"]["sha256"] = "0" * 64
        elif failure == "schema":
            row["evidence"]["blocks"][0]["unexpected"] = 1
        elif failure == "metadata":
            row["evidence"]["pages"][0]["number"] = True
        raw = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        pin = prep.sha(raw)
    with pytest.raises(ValueError):
        snapshot.decode_document(raw, pin)


@pytest.mark.parametrize("failure", [None, "mandate", "return", "descendants", "proof", "result", "close",
                                     "closed_pin", "closed_log", "closed_gate", "closed_row"])
def test_native_measurement_parent_requires_normal_closure(
        captured, document_measurements, tmp_path, monkeypatch, failure):
    from apps.lab import r5_t2_supervision as sup
    from apps.lab import r5_t2_snapshot as snapshot
    from infra.adapters import index_translate_runtime as runtime
    from types import SimpleNamespace

    document = _prepare_observed(captured)
    vocabulary = document_measurements[-1]
    root = tmp_path / "resources"
    root.mkdir()
    binroot = root / "bin"
    binroot.mkdir()
    model, manifest = root / "model.gguf", root / "manifest.json"
    model.touch()
    manifest.touch()
    resources = runtime.IndexTranslateResources(binroot, model, manifest)
    folder = tmp_path / "measurement"
    # CI's Linux venv interpreter is a symlink. Represent the admitted native
    # executable with a regular file; keep the real no-reparse guard enabled.
    interpreter = root / "python.exe"
    interpreter.touch()
    monkeypatch.setattr(sup.sys, "executable", str(interpreter))
    monkeypatch.setattr(sup.host, "require_host", lambda: None)
    monkeypatch.setattr(sup.host, "offline", lambda report: pytest.fail("unexpected network check"))
    monkeypatch.setattr(sup.host, "memory", lambda: (32 * sup.host.GIB, 16 * sup.host.GIB))
    monkeypatch.setattr(sup.shutil, "disk_usage", lambda p: SimpleNamespace(free=50 * sup.host.GIB))
    monkeypatch.setattr(sup, "_pins", lambda: {"apps/lab/r5_t2_supervision.py": "a" * 64})
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    request = sup.measurement_request(document, vocabulary, resources)
    request_pin = prep.sha(sup._canonical(request))
    mandate = sup._canonical({"contract": "r5.t2.measurement-mandate.v2",
                              "request": request_pin, "local_processing": True,
                              "personal_use_license_confirmed": True,
                              "vocabulary_only_authorized": True, "generation_authorized": False})
    mandate_pin = prep.sha(mandate)
    calls = []
    name = "Local\\R5-extraction-" + "a" * 32

    class Process:
        pid = 100
        returncode = None

        def poll(self):
            if self.returncode is None:
                gate = sup.host.load(folder / "job_assigned.json")
                proof = {**gate, "worker_pid": 101, "parent_pid": 100, "exact_job_member": True}
                if failure == "proof":
                    proof["exact_job_member"] = False
                sup.host.dump(folder / "job_membership.json", proof)
                sup.host.dump(folder / "vocabulary_started.json", {"vocab_only": True})
                rows = []

                def record(i, prompt, data, pin):
                    effect._write(folder / f"{i:06d}.prompt", prompt)
                    effect._write(folder / f"{i:06d}.json", data)
                    rows.append({"prompt": prep.sha(prompt), "record": pin})

                prep.measure_document(document, vocabulary,
                                      lambda prompt: [*prep.PREFIX, 123, *prep.SUFFIX], record)
                if failure == "result":
                    rows[-1]["record"] = "0" * 64
                sup.host.dump(folder / "worker_result.json", {"request": request_pin,
                              "mandate": mandate_pin, "vocab_only": True,
                              "vocabulary_released": True, "rows": rows, "guard": {}})
                self.returncode = 1 if failure == "return" else 0
            return self.returncode

        def wait(self, timeout):
            return self.returncode

        def kill(self):
            pytest.fail("completed synthetic worker must not be killed")

    class Job:
        def __init__(self):
            self.name = name
            calls.append("job")

        def assign(self, proc):
            calls.append("assign")
            assert not (folder / "job_assigned.json").exists()

        def active(self):
            return 1 if failure == "descendants" else 0

        def peak(self):
            return 100

        def close(self):
            calls.append("close")
            if failure == "close":
                raise RuntimeError("synthetic close failure")

    def launch(command, **kwargs):
        assert command[0] == request["python"] == str(interpreter)
        assert command[1:4] == ["-I", "-S", "-B"]
        assert not (folder / "job_assigned.json").exists()
        calls.append("launch")
        return Process()

    monkeypatch.setattr(sup.host, "Job", Job)
    monkeypatch.setattr(sup.subprocess, "Popen", launch)
    if failure is None or failure.startswith("closed_"):
        measured = sup.measure_supervised(document, vocabulary, resources, folder, mandate, mandate_pin)
        assert len(prep.prepare_document_requests(document, measured, vocabulary)) == 3
        assert sup.host.load(folder / "supervision.json")["status"] == "MEASUREMENT_COMPLETE_NO_GENERATION"
        assert snapshot.decode_document((folder / "document.json").read_bytes(),
                                        request["snapshot_sha256"]) == document
        pin = sup.host.sha(folder / "supervision.json")
        assert sup.admit_measurement(folder, pin, document, vocabulary, resources) == measured
        if failure is not None:
            if failure == "closed_pin":
                pin = "0" * 64
            else:
                name = {"closed_log": "worker.log", "closed_gate": "job_assigned.json",
                        "closed_row": "000003.json"}[failure]
                with (folder / name).open("ab") as stream:
                    stream.write(b" ")
            with pytest.raises((RuntimeError, ValueError)):
                sup.admit_measurement(folder, pin, document, vocabulary, resources)
    else:
        with pytest.raises(RuntimeError):
            sup.measure_supervised(document, vocabulary, resources, folder, mandate,
                                   "0" * 64 if failure == "mandate" else mandate_pin)
        if failure == "mandate":
            assert not folder.exists() and not calls
        else:
            assert sup.host.load(folder / "supervision.json")["status"] == "STOPPED"
    if failure != "mandate":
        assert calls == ["job", "launch", "assign", "close"]


@pytest.mark.parametrize("failure", ["ram", "commit", "disk", "deadline", "workspace"])
def test_measurement_guard_rejects_before_effect(tmp_path, monkeypatch, failure):
    from apps.lab import r5_t2_supervision as sup
    from types import SimpleNamespace
    monkeypatch.setattr(sup.host, "memory", lambda: (
        1 if failure == "ram" else 32 * sup.host.GIB,
        1 if failure == "commit" else 16 * sup.host.GIB))
    monkeypatch.setattr(sup.shutil, "disk_usage", lambda p: SimpleNamespace(
        free=1 if failure == "disk" else 50 * sup.host.GIB))
    monkeypatch.setattr(sup.time, "monotonic", lambda: sup.LIMIT if failure == "deadline" else 1)
    if failure == "workspace":
        monkeypatch.setattr(sup, "OUTPUT_BYTES", 1)
        (tmp_path / "oversize").write_bytes(b"too much")
    with pytest.raises(RuntimeError, match="measurement"):
        sup._guard(tmp_path, {"snapshot_bytes": 0, "vocabulary_bytes": 0}, {}, 0)



@pytest.mark.parametrize("failure", ["ram", "commit", "disk", "deadline", "workspace", "authority"])
def test_generation_aggregate_guard(tmp_path, monkeypatch, failure):
    from apps.lab import r5_t2_supervision as sup
    from types import SimpleNamespace
    folder, measurement, authority = (tmp_path / x for x in ("generation", "measurement", "effect"))
    for p in (folder, measurement, authority):
        p.mkdir()
        (p / "record").write_bytes(b"x" * 10)
    monkeypatch.setattr(sup.host, "memory", lambda: (
        1 if failure == "ram" else 32 * sup.host.GIB,
        1 if failure == "commit" else 16 * sup.host.GIB))
    monkeypatch.setattr(sup.shutil, "disk_usage", lambda p: SimpleNamespace(
        free=1 if failure == "disk" else 50 * sup.host.GIB))
    monkeypatch.setattr(sup.time, "monotonic", lambda: 21600 if failure == "deadline" else 1)
    if failure in ("workspace", "authority"):
        monkeypatch.setattr(sup.host, "GIB", 1024 * 1024 + 29)
        # Three roots contribute 30 bytes, exceeding the remaining 29.
        # Keep RAM and disk thresholds otherwise satisfied.
        if failure == "authority":
            (authority / "extra").write_bytes(b"x")
    reservations = ((SimpleNamespace(directory=authority), "synthetic"),)
    with pytest.raises(RuntimeError, match="generation"):
        sup._generation_guard(folder, measurement, reservations, {}, 0)


def test_native_configuration_admits_measurement_before_reservation(configured_translation, monkeypatch):
    from apps.bootstrap import translation_factory as factory
    document, _, _, vocab, requests, mandates, config = configured_translation
    calls = []

    def reject(*args):
        calls.append(args)
        raise RuntimeError("measurement provenance rejected")

    monkeypatch.setattr(factory.supervision, "admit_measurement", reject)
    with pytest.raises(RuntimeError, match="provenance"):
        factory.translate_native_document(config, document, vocab, config.resources.binroot / "measure",
                                          "0" * 64, mandates, config.resources.binroot / "generate")
    assert len(calls) == 1
    assert all(not effect._location(r).exists() for r in requests)


@pytest.mark.parametrize("failure", [None, "destination", "tokens", "observation", "transport",
                                     "inventory", "return", "descendants", "proof", "close",
                                     "reconcile", "reconcile_pin", "reconcile_stopped",
                                     "reconcile_request", "reconcile_observation",
                                     "reconcile_transport", "reconcile_receipt",
                                     "reconcile_historical", "reconcile_unknown",
                                     "reconcile_inventory", "reconcile_proof",
                                     "partial", "partial_reconcile", "partial_order", "partial_unknown",
                                     "partial_missing", "partial_corrupt", "partial_reserved",
                                     "partial_duplicate", "partial_empty", "partial_full", "retake", "cancel"])
def test_native_translation_integral_supervision(captured, document_measurements, tmp_path,
                                                 monkeypatch, failure):
    """Real parent/worker, authority and server lifecycle; no native process or inference."""
    from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
    from apps.bootstrap.translation_factory import measure_native_document, translate_native_document
    from apps.lab import r5_t2_supervision as sup
    from infra.adapters import index_translate_runtime as runtime
    from types import SimpleNamespace

    if failure == "reconcile_historical":
        previous_pins = sup._pins()
        previous_pins.pop("core/chunking/prose_math.py")
        monkeypatch.setattr(sup, "_pins", lambda: previous_pins)

    document = _prepare_observed(captured)
    vocabulary = document_measurements[-1]
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    authority_root = tmp_path / effect.ROOT_NAME
    authority_root.mkdir()
    model = Path(effect._model())
    model.parent.mkdir()
    model.touch()
    binroot = model.parent / "bin"
    binroot.mkdir()
    manifest = model.parent / "manifest.json"
    manifest.touch()
    interpreter = model.parent / "python.exe"
    interpreter.touch()
    resources = runtime.IndexTranslateResources(binroot, model, manifest)
    measurement, generation = tmp_path / "measure", tmp_path / "generate"
    monkeypatch.setattr(sup.sys, "executable", str(interpreter))
    monkeypatch.setattr(sup.host, "require_host", lambda: None)
    monkeypatch.setattr(sup.host, "offline", lambda report: pytest.fail("unexpected network check"))
    monkeypatch.setattr(sup.host, "memory", lambda: (32 * sup.host.GIB, 16 * sup.host.GIB))
    monkeypatch.setattr(sup.shutil, "disk_usage", lambda p: SimpleNamespace(free=50 * sup.host.GIB))
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    monkeypatch.setattr(sup.server, "no_other_engines", lambda report: None)
    monkeypatch.setattr(runtime, "verify_resources", lambda r, check: check())
    monkeypatch.setattr(sup.server, "_port", lambda: 12345)
    monkeypatch.setattr(sup.server.secrets, "token_hex", lambda n: "synthetic-key")
    template = "integral synthetic template"
    monkeypatch.setattr(runtime, "TEMPLATE_SHA256", prep.sha(template.encode()))
    monkeypatch.setattr(prep, "TEMPLATE_SHA256", runtime.TEMPLATE_SHA256)
    config = DocumentTranslationConfiguration(TranslationProviderId.INDEX_TRANSLATE,
                                              prep.profile_digest(), resources)
    jobs, worker_errors, launches, sends = [], [], [], []
    requests = ()
    current_job = None
    token_calls = []

    confirmed_before = set()

    def no_receipts():
        assert {i for i, r in enumerate(requests)
                if ((effect._location(r) / "receipt.json").exists()
                    or (effect._location(r) / "retake/receipt.json").exists())} == confirmed_before

    class Vocabulary:
        def __init__(self, binroot, model, check):
            self.check = check

        def __enter__(self):
            self.check()
            launches.append("vocabulary")
            return self

        def tokenize(self, prompt):
            self.check()
            token_calls.append(prompt)
            return [*prep.PREFIX, 123 + len(token_calls), *prep.SUFFIX]

        def __exit__(self, *args):
            launches.append("vocabulary_released")

    monkeypatch.setattr(sup, "NativeVocabulary", Vocabulary)

    class Job:
        def __init__(self):
            self.name = "Local\\R5-extraction-" + f"{len(jobs)+1:032x}"
            self.closed = False
            self.assigned = False
            self.generation = len(jobs) == 1
            jobs.append(self)

        def assign(self, proc):
            assert not (proc.folder / "job_assigned.json").exists()
            self.assigned = True

        def active(self):
            return 1 if self.generation and failure == "descendants" else 0

        def peak(self):
            return 100

        def close(self):
            no_receipts()
            if self.generation and failure == "close":
                raise RuntimeError("synthetic Job close failure")
            self.closed = True

    monkeypatch.setattr(sup.host, "Job", Job)
    monkeypatch.setattr(sup.host, "in_exact_job", lambda name: (
        current_job is not None and current_job.name == name and current_job.assigned
        and not current_job.closed))

    class Worker:
        pid = 101

        def __init__(self, command):
            self.command = command
            self.folder = Path(command[command.index("--folder") + 1])
            self.returncode = None

        def poll(self):
            nonlocal current_job
            if self.returncode is not None:
                return self.returncode
            if failure == "cancel" and "--generation" in self.command:
                return None
            gate = sup.host.load(self.folder / "job_assigned.json")
            current_job = jobs[-1]
            assert current_job.name == gate["job_name"] and current_job.assigned
            capture = "--generation" in self.command
            try:
                worker = sup._generation_worker if capture else sup._worker
                worker(self.folder, gate["job_name"],
                       self.command[self.command.index("--request-pin") + 1],
                       self.command[self.command.index("--mandate-pin") + 1])
                no_receipts()
                if capture:
                    if failure == "observation":
                        with (self.folder / "000003.observation.json").open("ab") as stream:
                            stream.write(b" ")
                    elif failure == "transport":
                        with (effect._location(requests[-1]) / "transport.json").open("ab") as stream:
                            stream.write(b" ")
                    elif failure == "inventory":
                        (self.folder / "unexpected.json").touch()
                    elif failure == "proof":
                        path = self.folder / "job_membership.json"
                        proof = sup.host.load(path)
                        proof["exact_job_member"] = False
                        path.write_text(json.dumps(proof), encoding="utf-8")
                self.returncode = 1 if capture and failure == "return" else 0
            except Exception as exc:
                worker_errors.append(exc)
                self.returncode = 1
            finally:
                current_job = None
            return self.returncode

        def wait(self, timeout):
            return self.returncode

        def kill(self):
            if failure == "cancel":
                assert jobs[-1].closed
                self.returncode = -1
                return
            pytest.fail("synthetic worker already exited")

    class Server:
        pid = 102

        def __init__(self):
            self.returncode = None

        def poll(self):
            return self.returncode

        def terminate(self):
            no_receipts()
            launches.append("server_stopped")
            self.returncode = 1

        def wait(self, timeout):
            assert timeout == 10
            return self.returncode

    def launch(command, **kwargs):
        if command[0] == str(interpreter):
            assert command[1:4] == ["-I", "-S", "-B"]
            launches.append("generation_worker" if "--generation" in command else "measurement_worker")
            return Worker(command)
        assert command[0] == str(binroot / "llama-server.exe")
        assert current_job is jobs[-1] and current_job.generation
        launches.append("server")
        return Server()

    monkeypatch.setattr(sup.subprocess, "Popen", launch)
    request = sup.measurement_request(document, vocabulary, resources)
    mandate = sup._canonical({"contract": "r5.t2.measurement-mandate.v2",
                              "request": prep.sha(sup._canonical(request)),
                              "local_processing": True, "personal_use_license_confirmed": True,
                              "vocabulary_only_authorized": True, "generation_authorized": False})
    measured = measure_native_document(config, document, vocabulary, measurement,
                                       mandate, prep.sha(mandate))
    assert jobs[0].closed and not worker_errors
    assert len(token_calls) == 3
    pin = sup.host.sha(measurement / "supervision.json")
    objectives = prep.prepare_document_objectives(document)
    requests = prep.prepare_document_requests(document, measured, vocabulary)
    mandates = tuple((raw, prep.sha(raw)) for raw in
                     (json.dumps(effect.mandate_fields(r)).encode() for r in requests))
    streams = tuple(effect_fixture.stream((r, m, p, prompt, o), translated)
                    for r, (m, p), (prompt, _, _), o, translated in
                    zip(requests, mandates, measured, objectives,
                        ("Dados {v0} y {v1}, siga.", "Leyenda", "Conclusión"), strict=True))
    messages = {o.user_message: row[0].decode() for o, row in zip(objectives, measured, strict=True)}
    tokens = {row[0].decode(): json.loads(row[1])["token_ids"] for row in measured}
    props = {"default_generation_settings": {"n_ctx": 4096, "params": {"speculative.types": "none"}},
             "total_slots": 1, "build_info": "b12024-ddf48f85c", "model_ftype": "Q8_0",
             "model_path": str(model), "chat_template": template, "eos_token": "<|endoftext|>",
             "modalities": {"vision": False, "video": False, "audio": False}}
    checked = []
    selected_indices = (0, 2) if failure is not None and failure.startswith("partial") else (0, 1, 2)

    def http(port, key, path, body=None):
        assert (port, key) == (12345, "synthetic-key")
        assert current_job is jobs[-1] and current_job.generation
        if path == "/health":
            return 200, {"status": "ok"}
        if path == "/props":
            return 200, props
        if path == "/apply-template":
            return 200, {"prompt": messages[body["messages"][0]["content"]]}
        if not body["add_special"]:
            return 200, {"tokens": [{"<|im_end|>": 248046, "<|endoftext|>": 248044}[body["content"]]]}
        checked.append(body["content"])
        ids = list(tokens[body["content"]])
        if failure == "tokens" and len(checked) == len(requests):
            ids[3] += 1
        return 200, {"tokens": ids}

    def send(port, key, body, target, check, stop):
        assert len(checked) == len(selected_indices)
        no_receipts()
        check()
        index = selected_indices[len(sends)]
        assert body == requests[index].body
        target.write_bytes(streams[index])
        sends.append(body)

    monkeypatch.setattr(runtime, "request", http)
    monkeypatch.setattr(effect, "send_once", send)
    if failure == "destination":
        generation.mkdir()
    args = (config, document, vocabulary, measurement, pin, mandates, generation)
    if failure == "cancel":
        with pytest.raises(sup.BatchInterrupted):
            translate_native_document(*args, cancel=lambda: True)
        assert jobs[-1].closed and not sends and not worker_errors
        assert sup.host.load(generation / "supervision.json")["status"] == "INTERRUPTED"
        assert (tmp_path / "admission.generate.json").is_file()
        no_receipts()
        return
    if failure == "retake":
        from apps.bootstrap.translation_factory import GenerationNotStarted, reconcile_native_document

        pins = []
        monkeypatch.setattr(sup.host, "memory", lambda: (sup.host.GIB, 16 * sup.host.GIB))
        with pytest.raises(GenerationNotStarted):
            translate_native_document(*args, on_not_started=pins.append)
        assert len(pins) == 1 and len(pins[0]) == len(requests)
        initial = _authority_snapshot()
        assert len(jobs) == 1 and not sends and not generation.exists()
        assert all(not (effect._location(r) / "retake").exists() for r in requests)
        retake_mandates = tuple((raw, prep.sha(raw)) for raw in (
            effect._json(effect.retake_mandate_fields(r, proof))
            for r, proof in zip(requests, pins[0], strict=True)))
        retry = (*args[:5], retake_mandates, generation)
        with pytest.raises(GenerationNotStarted, match="not remediated"):
            translate_native_document(*retry)
        assert _authority_snapshot() == initial and len(jobs) == 1 and not sends
        monkeypatch.setattr(sup.host, "memory", lambda: (32 * sup.host.GIB, 16 * sup.host.GIB))
        original = effect._write_receipt

        def fail_last(path, data):
            if path == effect._location(requests[-1]) / "retake/receipt.json":
                raise OSError("synthetic retake receipt failure")
            original(path, data)

        monkeypatch.setattr(effect, "_write_receipt", fail_last)
        with pytest.raises(OSError, match="retake receipt failure"):
            translate_native_document(*retry)
        monkeypatch.setattr(effect, "_write_receipt", original)
        assert len(jobs) == 2 and jobs[-1].closed and not worker_errors
        assert sends == [r.body for r in requests]
        assert all(not (effect._location(r) / "receipt.json").exists() for r in requests)
        assert all((effect._location(r) / "retake/receipt.json").is_file() for r in requests[:-1])
        before_reconcile = _authority_snapshot()
        assert all(before_reconcile[k] == v for k, v in initial.items())
        generation_pin = sup.host.sha(generation / "supervision.json")

        def forbidden(*args, **kwargs):
            pytest.fail("retake reconciliation must not launch, send or reserve")

        monkeypatch.setattr(sup.subprocess, "Popen", forbidden)
        monkeypatch.setattr(runtime, "request", forbidden)
        monkeypatch.setattr(effect, "send_once", forbidden)
        monkeypatch.setattr(effect, "retake", forbidden)
        restored = reconcile_native_document(*retry, generation_pin)
        after = _authority_snapshot()
        assert len(after) == len(before_reconcile) + 1
        assert all(after[k] == v for k, v in before_reconcile.items())
        assert restored == effect.recover_document(document, measured, vocabulary, retake_mandates)
        monkeypatch.setattr(effect, "_write", forbidden)
        assert reconcile_native_document(*retry, generation_pin) == restored
        assert _authority_snapshot() == after
        with pytest.raises(ValueError, match="already reserved"):
            translate_native_document(*retry[:-1], tmp_path / "another_generation")
        assert len(jobs) == 2 and len(sends) == len(requests) and _authority_snapshot() == after
        return
    if failure is not None and failure.startswith("partial"):
        from apps.bootstrap.translation_factory import reconcile_native_document

        selection = tuple(effect.effect_digest(requests[i]) for i in selected_indices)
        # Establish the complement on the same original subject, with the
        # canonical single-effect protocol and synthetic transport only.
        if failure != "partial_missing":
            reservation = effect.reserve(requests[1], *mandates[1])
            monkeypatch.setattr(effect, "send_once", lambda *a: a[3].write_bytes(streams[1]))
            effect.dispatch(reservation, 12345, "synthetic", lambda: None, lambda: None)
            closure = {**_synthetic_closure(), "effect": effect.effect_digest(requests[1]),
                       "started_sha256": prep.sha(effect._started(
                           requests[1], mandates[1][0], reservation.directory)),
                       "transport_sha256": prep.sha(streams[1]), "http_status": 200}
            effect.confirm(requests[1], *mandates[1], measured[1][0], closure)
            confirmed_before.add(1)
            monkeypatch.setattr(effect, "send_once", send)
        if failure == "partial_order":
            selection = selection[::-1]
        elif failure == "partial_unknown":
            selection = (selection[0], "0" * 64)
        elif failure == "partial_duplicate":
            selection = (selection[0], selection[0])
        elif failure == "partial_empty":
            selection = ()
        elif failure == "partial_full":
            selection = tuple(effect.effect_digest(r) for r in requests)
        elif failure == "partial_corrupt":
            (effect._location(requests[1]) / "receipt.json").write_bytes(b"{}")
        elif failure == "partial_reserved":
            effect.reserve(requests[-1], *mandates[-1])
        before = _authority_snapshot()
        if failure not in ("partial", "partial_reconcile"):
            with pytest.raises((ValueError, RuntimeError, OSError, KeyError)):
                translate_native_document(*args, selection=selection)
            assert _authority_snapshot() == before
            assert len(jobs) == 1 and not sends and not generation.exists()
            return
        if failure == "partial_reconcile":
            original = effect._write_receipt

            def fail_last(path, data):
                if path == effect._location(requests[-1]) / "receipt.json":
                    raise OSError("synthetic partial receipt failure")
                original(path, data)

            monkeypatch.setattr(effect, "_write_receipt", fail_last)
            with pytest.raises(OSError, match="partial receipt failure"):
                translate_native_document(*args, selection=selection)
            monkeypatch.setattr(effect, "_write_receipt", original)
            before_reconcile = _authority_snapshot()
            report_pin = sup.host.sha(generation / "supervision.json")

            def forbidden(*args, **kwargs):
                pytest.fail("reconciliation must not launch or send")

            monkeypatch.setattr(sup.subprocess, "Popen", forbidden)
            monkeypatch.setattr(runtime, "request", forbidden)
            monkeypatch.setattr(effect, "send_once", forbidden)
            restored = reconcile_native_document(*args, report_pin, selection=selection)
            after = _authority_snapshot()
            assert len(after) == len(before_reconcile) + 1
            assert all(after[k] == v for k, v in before_reconcile.items())
            monkeypatch.setattr(effect, "_write", forbidden)
            assert reconcile_native_document(*args, report_pin, selection=selection) == restored
            assert _authority_snapshot() == after
        else:
            restored = translate_native_document(*args, selection=selection)
        assert len(restored) == 3 and jobs[-1].closed and not worker_errors
        assert restored == effect.recover_document(document, measured, vocabulary, mandates)
        after = _authority_snapshot()
        assert all(after[k] == v for k, v in before.items())
        assert len(jobs) == 2 and sends == [requests[i].body for i in selected_indices]
        assert len(token_calls) == 3 and len(checked) == 2
        saved = sup.host.load(generation / "request.json")
        assert saved["contract"] == "r5.t2.generation.v2" and saved["selection"] == list(selection)
        assert saved["effects"] == [
            {"candidate": requests[i].digest, "mandate": mandates[i][1]} for i in selected_indices]
        assert saved["snapshot_sha256"] == request["snapshot_sha256"]
        assert not (generation / "000003.observation.json").exists()
        return
    if failure is not None and failure.startswith("reconcile"):
        from apps.bootstrap.translation_factory import reconcile_native_document

        original = effect._write_receipt

        def fail_second(path, data):
            if path == effect._location(requests[1]) / "receipt.json":
                raise OSError("synthetic receipt write failure")
            original(path, data)

        monkeypatch.setattr(effect, "_write_receipt", fail_second)
        with pytest.raises(OSError, match="receipt write failure"):
            translate_native_document(*args)
        monkeypatch.setattr(effect, "_write_receipt", original)
        report_path = generation / "supervision.json"
        assert sup.host.load(report_path)["status"] == "GENERATION_COMPLETE_UNCONFIRMED"
        assert jobs[-1].closed and not worker_errors and len(sends) == 3
        assert (effect._location(requests[0]) / "receipt.json").exists()
        assert all(not (effect._location(r) / "receipt.json").exists() for r in requests[1:])
        generation_pin = sup.host.sha(report_path)
        if failure == "reconcile_pin":
            generation_pin = "0" * 64
        elif failure == "reconcile_stopped":
            report = sup.host.load(report_path)
            report["status"] = "STOPPED"
            report_path.write_text(json.dumps(report), encoding="utf-8")
            generation_pin = sup.host.sha(report_path)
        elif failure == "reconcile_request":
            (generation / "request.json").write_bytes(b"{}")
        elif failure == "reconcile_observation":
            with (generation / "000003.observation.json").open("ab") as stream:
                stream.write(b" ")
        elif failure == "reconcile_transport":
            with (effect._location(requests[-1]) / "transport.json").open("ab") as stream:
                stream.write(b" ")
        elif failure == "reconcile_receipt":
            (effect._location(requests[0]) / "receipt.json").write_bytes(b"{}")
        elif failure == "reconcile_inventory":
            (generation / "unexpected.json").write_bytes(b"{}")
        elif failure == "reconcile_proof":
            proof_path = generation / "job_membership.json"
            proof = sup.host.load(proof_path)
            proof["exact_job_member"] = False
            proof_path.write_text(json.dumps(proof), encoding="utf-8")
            # Independently admit the altered report to exercise proof validation,
            # not merely the outer hash guard.
            report = sup.host.load(report_path)
            report["proof_sha256"] = sup.host.sha(proof_path)
            report_path.write_text(json.dumps(report), encoding="utf-8")
            generation_pin = sup.host.sha(report_path)
        if failure in ("reconcile_historical", "reconcile_unknown"):
            original_code = sup._pins()
            if failure == "reconcile_historical":
                monkeypatch.setattr(sup, "_PR117_CODE_SHA256",
                                    prep.sha(sup._canonical(original_code)))
            monkeypatch.setattr(sup, "_pins", lambda: {p: "f" * 64 for p in original_code})
        before = _authority_snapshot()

        def forbidden(*args, **kwargs):
            pytest.fail("reconciliation must not launch or dispatch")

        monkeypatch.setattr(sup.subprocess, "Popen", forbidden)
        monkeypatch.setattr(runtime, "request", forbidden)
        for name in ("reserve", "reserve_document", "retake", "dispatch", "dispatch_document", "send_once"):
            monkeypatch.setattr(effect, name, forbidden)
        if failure in ("reconcile", "reconcile_historical"):
            restored = reconcile_native_document(*args, generation_pin)
            assert len(restored) == 3
            assert restored == effect.recover_document(document, measured, vocabulary, mandates)
            after = _authority_snapshot()
            assert all(after[k] == v for k, v in before.items())
            assert len(after) == len(before) + 2
            monkeypatch.setattr(effect, "_write", forbidden)
            assert reconcile_native_document(*args, generation_pin) == restored
            assert _authority_snapshot() == after
        else:
            with pytest.raises((ValueError, RuntimeError)):
                reconcile_native_document(*args, generation_pin)
            assert _authority_snapshot() == before
        assert len(jobs) == 2 and len(sends) == 3
        return
    if failure is None:
        restored = translate_native_document(*args)
        assert len(restored) == 3 and jobs[-1].closed and not worker_errors
        assert sup.host.load(generation / "supervision.json")["status"] == "GENERATION_COMPLETE_UNCONFIRMED"
        assert all((effect._location(r) / "receipt.json").is_file() for r in requests)
        assert effect.recover_document(document, measured, vocabulary, mandates) == restored
    else:
        with pytest.raises((RuntimeError, ValueError)):
            translate_native_document(*args)
        no_receipts()
        if failure == "destination":
            assert len(jobs) == 1 and all(not effect._location(r).exists() for r in requests)
            return
        assert sup.host.load(generation / "supervision.json")["status"] == "STOPPED"
        if failure == "tokens":
            assert worker_errors and "live tokenization differs" in str(worker_errors[-1])
        else:
            assert not worker_errors
    assert len(jobs) == 2
    assert launches == ["measurement_worker", "vocabulary", "vocabulary_released",
                        "generation_worker", "server", "server_stopped"]
    assert len(sends) == (0 if failure == "tokens" else 3)
    assert len(token_calls) == 3
    with pytest.raises(ProtectedUnitError, match="already reserved"):
        translate_native_document(*args[:-1], tmp_path / "another_generation")
    assert len(jobs) == 2


def _read_recovery(document, measurements, vocab, mandates, config, monkeypatch):
    from apps.bootstrap import translation_factory as factory

    monkeypatch.setattr(factory.supervision, "admit_measurement", lambda *a: measurements)

    def forbidden(*args, **kwargs):
        pytest.fail("partial recovery must not perform an effect or mutate authority")

    for name in ("reserve", "reserve_document", "retake", "dispatch",
                 "dispatch_document", "confirm", "confirm_document", "_write", "send_once"):
        monkeypatch.setattr(effect, name, forbidden)
    monkeypatch.setattr(factory.supervision, "supervise_generation", forbidden)
    return factory.recover_native_document(
        config, document, vocab, config.resources.binroot / "measure", "a" * 64, mandates)


def _authority_snapshot():
    root = Path.home() / effect.ROOT_NAME
    return {str(path.relative_to(root)): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def _recovery_config(tmp_path):
    from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
    from infra.adapters.index_translate_runtime import IndexTranslateResources
    return DocumentTranslationConfiguration(
        TranslationProviderId.INDEX_TRANSLATE, prep.profile_digest(),
        IndexTranslateResources(tmp_path, Path(effect._model()), tmp_path / "manifest.json"))


def test_partial_recovery_retains_confirmed_prefix(reserved_document, tmp_path, monkeypatch):
    document, objectives, measurements, vocab, reservations, _ = reserved_document
    observed, calls = _observe_document(reserved_document, monkeypatch)
    original = effect._write_receipt

    def fail_second(path, data):
        if path == reservations[1][0].directory / "receipt.json":
            raise OSError("synthetic receipt write failure")
        original(path, data)

    monkeypatch.setattr(effect, "_write_receipt", fail_second)
    with pytest.raises(OSError, match="receipt write failure"):
        effect.confirm_document(document, measurements, vocab, reservations, observed, _synthetic_closure())
    mandates = tuple((r.mandate, pin) for r, pin in reservations)
    first, pin = reservations[0]
    expected = effect.recover(first.request, first.mandate, pin, measurements[0][0], objectives[0])
    before = _authority_snapshot()
    rows = _read_recovery(document, measurements, vocab, mandates,
                          _recovery_config(tmp_path), monkeypatch)
    assert tuple(row.state for row in rows) == ("RECOVERED", "UNKNOWN", "UNKNOWN")
    assert rows[0].restored == expected
    assert rows[1].restored is rows[2].restored is None
    assert tuple(row.effect_digest for row in rows) == tuple(
        effect.effect_digest(r.request) for r, _ in reservations)
    assert tuple(row.objective_digest for row in rows) == tuple(o.digest for o in objectives)
    assert _authority_snapshot() == before and len(calls) == 3


def test_partial_recovery_distinguishes_absence_and_partial_reservation(configured_translation, monkeypatch):
    document, _, measurements, vocab, requests, mandates, config = configured_translation
    folder = effect._location(requests[1])
    folder.mkdir(parents=True)
    (folder / "mandate.json").write_bytes(mandates[1][0])
    before = _authority_snapshot()
    rows = _read_recovery(document, measurements, vocab, mandates, config, monkeypatch)
    assert tuple(row.state for row in rows) == ("UNRESERVED", "UNKNOWN", "UNRESERVED")
    assert all(row.restored is None for row in rows)
    assert _authority_snapshot() == before


@pytest.mark.parametrize("corruption", ["receipt", "restoration"])
def test_partial_recovery_blocks_invalid_confirmed_result(reserved_document, tmp_path, monkeypatch, corruption):
    document, _, measurements, vocab, reservations, _ = reserved_document
    observed, calls = _observe_document(reserved_document, monkeypatch, marker_loss=corruption == "restoration")
    if corruption == "restoration":
        with pytest.raises(ProtectedUnitError):
            effect.confirm_document(document, measurements, vocab, reservations, observed, _synthetic_closure())
    else:
        effect.confirm_document(document, measurements, vocab, reservations, observed, _synthetic_closure())
        (reservations[0][0].directory / "receipt.json").write_bytes(b"{}")
    mandates = tuple((r.mandate, pin) for r, pin in reservations)
    before = _authority_snapshot()
    rows = _read_recovery(document, measurements, vocab, mandates, _recovery_config(tmp_path), monkeypatch)
    assert tuple(row.state for row in rows) == ("BLOCKED", "RECOVERED", "RECOVERED")
    assert rows[0].restored is None and rows[0].reason
    assert _authority_snapshot() == before and len(calls) == 3


@pytest.mark.parametrize("case", ["valid", "contradiction", "wrong_pin", "original", "retake_reserved"])
def test_partial_recovery_requires_independent_predecessor(configured_translation, monkeypatch, case):
    document, _, measurements, vocab, requests, mandates, config = configured_translation
    request = requests[0]
    first = effect.reserve(request, *mandates[0])
    proof = effect._json({"state": "NOT_STARTED", "phase": "PRE_JOB", "cause": "RAM guard",
                          "job_created": False, "worker_launch_attempted": False,
                          "available_ram": 1, "required_ram": 2,
                          **effect._binding(request, first.mandate)})
    effect.close_not_started(first, proof, prep.sha(proof))
    pin = "0" * 64 if case == "wrong_pin" else prep.sha(proof)
    raw = effect._json(effect.retake_mandate_fields(request, pin))
    if case != "original":
        mandates = ((raw, prep.sha(raw)), *mandates[1:])
    if case == "contradiction":
        (first.directory / "STARTED.json").write_bytes(b"contradiction")
    if case == "retake_reserved":
        effect.retake(request, raw, prep.sha(raw), 2)
    before = _authority_snapshot()
    rows = _read_recovery(document, measurements, vocab, mandates, config, monkeypatch)
    expected = {"valid": "NOT_STARTED", "contradiction": "BLOCKED", "wrong_pin": "BLOCKED",
                "original": "UNKNOWN", "retake_reserved": "UNKNOWN"}
    assert tuple(row.state for row in rows) == (expected[case], "UNRESERVED", "UNRESERVED")
    assert all(row.restored is None for row in rows)
    assert _authority_snapshot() == before


def test_partial_recovery_admits_all_mandates_before_authority(configured_translation, monkeypatch):
    document, _, measurements, vocab, _, mandates, config = configured_translation
    mandates = (*mandates[:-1], (mandates[-1][0], "0" * 64))
    monkeypatch.setattr(effect, "_location", lambda *a: pytest.fail("read before complete mandate admission"))
    with pytest.raises(ProtectedUnitError, match="mandate pin"):
        _read_recovery(document, measurements, vocab, mandates, config, monkeypatch)


@pytest.mark.parametrize("case", ["current", "historical", "unknown", "binding", "noncanonical"])
def test_closed_request_preserves_exact_producer_binding(monkeypatch, case):
    from apps.lab import r5_t2_supervision as sup

    old = {path: "a" * 64 for path in sup.CODE if path != "core/chunking/prose_math.py"}
    current = {path: "b" * 64 for path in sup.CODE}
    monkeypatch.setattr(sup, "_PR117_CODE_SHA256", prep.sha(sup._canonical(old)))
    expected = {"contract": "synthetic", "code": current, "plan": "original"}
    saved = dict(expected, code=current if case == "current" else old)
    if case == "unknown":
        saved["code"] = {**old, sup.CODE[0]: "c" * 64}
    if case == "binding":
        saved["plan"] = "different"
    raw = sup._canonical(saved) + (b" " if case == "noncanonical" else b"")
    if case in ("current", "historical"):
        assert sup._closed_request(raw, expected) == saved
    else:
        with pytest.raises((RuntimeError, ValueError)):
            sup._closed_request(raw, expected)

def test_partial_closed_request_rejects_historical_producer(monkeypatch):
    from apps.lab import r5_t2_supervision as sup

    historical = {path: "a" * 64 for path in sup.CODE if path != "core/chunking/prose_math.py"}
    current = {path: "b" * 64 for path in sup.CODE}
    monkeypatch.setattr(sup, "_PR117_CODE_SHA256", prep.sha(sup._canonical(historical)))
    expected = {"contract": "r5.t2.generation.v2", "code": current, "selection": ["effect"]}
    assert sup._closed_request(sup._canonical(expected), expected) == expected
    with pytest.raises((ValueError, RuntimeError), match="producer code"):
        sup._closed_request(sup._canonical(dict(expected, code=historical)), expected)

@pytest.mark.parametrize("entry", ["native", "recover", "reconcile", "measure", "compose"])
@pytest.mark.parametrize("failure", ["provider", "profile", "model"])
def test_native_entries_share_configuration_admission(configured_translation, monkeypatch, entry, failure):
    from apps.bootstrap import translation_factory as factory

    document, _, _, vocab, requests, mandates, config = configured_translation
    if failure == "provider":
        config = replace(config, provider_id="unknown")
    elif failure == "profile":
        config = replace(config, profile="0" * 64)
    else:
        config = replace(config, resources=replace(
            config.resources, model=config.resources.binroot / "other.gguf"))

    def forbidden(*args, **kwargs):
        pytest.fail("invalid configuration must not enter measurement or authority")

    monkeypatch.setattr(factory.supervision, "admit_measurement", forbidden)
    monkeypatch.setattr(factory.supervision, "measure_supervised", forbidden)
    for name in ("reserve", "reserve_document", "recover", "confirm", "dispatch", "_write"):
        monkeypatch.setattr(effect, name, forbidden)
    measure = config.resources.binroot / "measure"
    generate = config.resources.binroot / "generate"
    args = (config, document, vocab, measure, "0" * 64, mandates)
    before = _authority_snapshot()
    with pytest.raises(ValueError, match="unsupported translation provider/profile|model differs"):
        if entry == "native":
            factory.translate_native_document(*args, generate)
        elif entry == "recover":
            factory.recover_native_document(*args)
        elif entry == "reconcile":
            factory.reconcile_native_document(*args, generate, "0" * 64)
        elif entry == "measure":
            factory.measure_native_document(config, document, vocab, measure, b"", "0" * 64)
        else:
            factory.recover_native_composition(*args)
    assert _authority_snapshot() == before
    assert not measure.exists() and not generate.exists()


def test_native_composition_uses_admitted_measurements_and_existing_authority(
        confirmed_document, tmp_path, monkeypatch):
    from apps.bootstrap import translation_factory as factory
    from apps.document_reconstruction import recover_composition

    direct_args, _, sends = confirmed_document
    document, measured, vocab, mandates = direct_args
    config = _recovery_config(tmp_path)
    folder, pin = tmp_path / "measurement", "a" * 64
    admissions = []

    def admit(received_folder, received_pin, received_document, received_vocab, resources):
        assert (received_folder, received_document, received_vocab, resources) == (
            folder, document, vocab, config.resources)
        admissions.append(received_pin)
        if received_pin != pin:
            raise ValueError("measurement pin differs")
        return measured

    def forbidden(*args, **kwargs):
        pytest.fail("composition must not dispatch, measure, or mutate authority")

    monkeypatch.setattr(factory.supervision, "admit_measurement", admit)
    monkeypatch.setattr(factory.supervision, "measure_supervised", forbidden)
    monkeypatch.setattr(factory.supervision, "supervise_generation", forbidden)
    for name in ("reserve", "reserve_document", "retake", "confirm", "confirm_document",
                 "dispatch", "dispatch_document", "send_once", "_write"):
        monkeypatch.setattr(effect, name, forbidden)
    before = _authority_snapshot()
    expected = recover_composition(*direct_args)
    args = (config, document, vocab, folder, pin, mandates)
    with pytest.raises(ValueError, match="measurement pin differs"):
        factory.recover_native_composition(config, document, vocab, folder, "0" * 64, mandates)
    first = factory.recover_native_composition(*args)
    assert first == expected == factory.recover_native_composition(*args)
    changed = factory.recover_native_composition(*args, paper="letter", font_size=12)
    assert changed == recover_composition(*direct_args, paper="letter", font_size=12)
    assert changed.confirmed_input_digest == first.confirmed_input_digest
    assert changed.composition_digest != first.composition_digest
    assert changed.scientific_problems == first.scientific_problems == document.scientific_problems
    assert admissions == ["0" * 64, pin, pin, pin]
    assert _authority_snapshot() == before and len(sends) == 1 and not folder.exists()


def _jpeg_witness(*, gray=False, blank=False):
    import fitz

    pix = fitz.Pixmap(fitz.csGRAY if gray else fitz.csRGB, fitz.IRect(0, 0, 17, 16), 0)
    pix.clear_with(255)
    if not blank:
        pix.set_rect(fitz.IRect(0, 0, 8, 8), (0,) * pix.n)
    return pix.tobytes("jpg")


def _table_capture(asset):
    pdf, native = capture_fixture._fixture()
    paragraph, group = native["pages"][0]["blocks"]
    paragraph.pop("continues_prev")
    paragraph["content"] = [{"type": "text", "content": "Introduction."}]
    group.update(type="table", bbox=[0.1, 0.3, 0.8, 0.6])
    caption, body = group["content"]
    caption.update(type="table_caption", content=[{"type": "text", "content": "Table 2. Results"}])
    body.update(type="table_body", bbox=group["bbox"], content="<table><tr><td>CellXYZ</td></tr></table>")
    group["content"].append({"type": "table_footnote", "index": 3, "bbox": [0.1, 0.6, 0.8, 0.7],
                             "content": [{"type": "text", "content": "External note."}]})
    return capture_fixture._kwargs(pdf, native, asset=asset)


def test_table_preserves_visual_and_translates_external_text_only():
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.compiler.rendering.document_latex import render_document, validate_render_inputs
    from infra.adapters.mineru_middle import adapt_mineru_middle, validate_mineru_visuals

    asset = _jpeg_witness()
    evidence = adapt_mineru_middle(**_table_capture(asset))
    validate_mineru_visuals(evidence)
    document = decode_document(*encode_document(prepare_observed_document(evidence)))
    validate_render_inputs(document, 400)
    assert document.evidence.assets[0].evidence.data == asset
    objectives = prep.prepare_document_objectives(document)
    intro, caption, note = objectives
    assert "Introduction." in intro.user_message
    assert "Table {v0}. Results" in caption.user_message
    assert "External note." in note.user_message
    assert all("CellXYZ" not in o.user_message for o in objectives)
    replies = ("Introducción.", "Tabla {v0}. Resultados", "Nota externa.")
    restored = tuple(restore_objective(o, reply, o.digest)
                     for o, reply in zip(objectives, replies, strict=True))
    tex = render_document(document, restored, tuple(o.digest for o in objectives))
    assert "CellXYZ" not in tex and "<table>" not in tex
    assert tex.count(r"\includegraphics") == 1
    assert (tex.index(r"\begin{sourcegroup}") < tex.index("Tabla 2. Resultados")
            < tex.index("keepaspectratio") < tex.index("assets/" + prep.sha(asset) + ".jpg")
            < tex.index("Nota externa.") < tex.index(r"\end{sourcegroup}"))


def test_table_never_falls_back_to_transcription():
    from infra.adapters.mineru_middle import adapt_mineru_middle, validate_mineru_visuals

    kwargs = _table_capture(_jpeg_witness(blank=True))
    with pytest.raises(EvidenceError, match="uniform visual"):
        validate_mineru_visuals(adapt_mineru_middle(**kwargs))
    kwargs["assets"].clear()
    with pytest.raises(EvidenceError, match="asset set"):
        adapt_mineru_middle(**kwargs)


@pytest.mark.parametrize("gray", [False, True])
def test_visual_admission_checks_pixels_and_bounds(monkeypatch, gray):
    from core.extraction.document_evidence import DerivedAsset, EvidenceBlob, image_suffix
    from infra.adapters import mineru_middle as middle
    from types import SimpleNamespace

    def validate(data):
        assert image_suffix(data) == ".jpg"
        blob = EvidenceBlob(prep.sha(data), data)
        middle.validate_mineru_visuals(SimpleNamespace(
            assets=(DerivedAsset("a.jpg", blob), DerivedAsset("b.jpg", blob))))

    validate(_jpeg_witness(gray=gray))
    with pytest.raises(EvidenceError, match="uniform visual"):
        validate(_jpeg_witness(gray=gray, blank=True))
    with pytest.raises(EvidenceError, match="visual"):
        validate(b"\xff\xd8\xfftest\xff\xd9")
    monkeypatch.setattr(middle, "_MAX_VISUAL_PIXELS", 271)
    with pytest.raises(EvidenceError, match="oversized visual"):
        validate(_jpeg_witness(gray=gray))


@pytest.fixture
def configured_recovery_subject(tmp_path, monkeypatch, request):
    from apps.bootstrap.document_pipeline import DocumentPipelineConfiguration
    from apps.bootstrap.extraction_config import DocumentExtractionConfiguration, ExtractionProviderId
    from apps.bootstrap import translation_factory
    from apps.document_reconstruction import recover_composition
    from infra.adapters import miktex_compiler as compiler
    from infra.adapters.mineru_execution import MinerUConfiguration
    from infra.adapters.mineru_middle import PROFILE

    # New synthetic complete paragraph; don't modify the historical fixture/oracle.
    original_fixture = capture_fixture._fixture

    def complete_fixture():
        pdf, native = original_fixture()
        block = native["pages"][0]["blocks"][0]
        block.pop("continues_prev")
        block["content"] = [
            {"type": "text", "content": "Given "},
            {"type": "equation_inline", "content": "x^2"},
            {"type": "text", "content": " and "},
            {"type": "equation_inline", "content": "x^2"},
            {"type": "text", "content": ", proceed."},
        ]
        return pdf, native

    monkeypatch.setattr(capture_fixture, "_fixture", complete_fixture)
    # New synthetic capture with a decodable JPEG. Do not change the
    # historical fixture that deliberately preserves arbitrary asset bytes.
    original = capture_fixture._kwargs

    def jpeg_kwargs(*args, **kwargs):
        return original(*args, **kwargs, asset=_jpeg_witness())

    monkeypatch.setattr(capture_fixture, "_kwargs", jpeg_kwargs)
    case, source, receipt_pin, aggregate, aggregate_pin = capture_fixture._supervised_capture(
        tmp_path.resolve())
    document = prep.prepare_capture_document(
        case, source, aggregate, expected_receipt_sha256=receipt_pin,
        expected_aggregate_sha256=aggregate_pin, scientific_problems=("synthetic finding",))
    objectives = prep.prepare_document_objectives(document)
    assert len(objectives) == 2
    assert "Given {v0} and {v1}, proceed." in objectives[0].user_message
    assert objectives[1].user_message.endswith("\n\nCaption")
    attrs = [4] * 248044 + [2] * 276
    vocab = json.dumps({"attrs": attrs, "eog_ids": [248044, 248046, 248063, 248064, 248065],
                        "n_vocab": len(attrs), "reserved_ids": list(range(248044, 248320))}).encode()
    monkeypatch.setattr(prep, "VOCABULARY_SHA256", prep.sha(vocab))
    measurements = []
    for index, obj in enumerate(objectives):
        prompt = ("<|im_start|>user\n" + obj.user_message
                  + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n").encode()
        ids = [*prep.PREFIX, 123 + index, *prep.SUFFIX]
        raw = json.dumps({"prompt_sha256": prep.sha(prompt), "input_tokens": len(ids),
                          "token_ids": ids, "reserve": prep.RESERVE, "context": prep.CONTEXT,
                          "fits": True, "add_special": True, "parse_special": True,
                          "enable_thinking": False, "objective_digest": obj.digest,
                          "profile_digest": prep.profile_digest()}).encode()
        measurements.append((prompt, raw, prep.sha(raw)))
    measured = tuple(measurements)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / effect.ROOT_NAME).mkdir()
    requests = prep.prepare_document_requests(document, measured, vocab)
    reservations, streams = [], []
    translations = ("Dados {v0} y {v1}, siga.", "Leyenda")
    for candidate, objective, (prompt, _, _), text in zip(requests, objectives, measured, translations, strict=True):
        mandate = json.dumps(effect.mandate_fields(candidate)).encode()
        pin = prep.sha(mandate)
        reservations.append((effect.reserve(candidate, mandate, pin), pin))
        streams.append(effect_fixture.stream((candidate, mandate, pin, prompt, objective), text))
    reserved = document, objectives, measured, vocab, tuple(reservations), tuple(streams)
    observed, calls = _observe_document(reserved, monkeypatch)
    restored = effect.confirm_document(document, measured, vocab, tuple(reservations), observed,
                                       _synthetic_closure())
    assert [s.text for s in restored[0].spans if s.kind == "math"] == ["x^2", "x^2"]
    assert restored[1].spans[0].text == "Leyenda"
    mandates = tuple((r.mandate, pin) for r, pin in reservations)
    composition = recover_composition(document, measured, vocab, mandates, paper="letter")
    config = DocumentPipelineConfiguration(
        DocumentExtractionConfiguration(ExtractionProviderId.MINERU, PROFILE,
                                        MinerUConfiguration(tmp_path, tmp_path, 60)),
        _recovery_config(tmp_path), paper="letter")
    folder, measurement_pin = tmp_path / "measurement", "a" * 64
    workspace, compilation_pin = tmp_path / "compilation", "b" * 64
    workspace.mkdir()
    pdf = workspace / "document.pdf"
    raw_pdf = b"%PDF-1.7\nsynthetic transfer witness\n%%EOF"
    pdf.write_bytes(raw_pdf)
    artifact = compiler.CompiledArtifact(pdf, prep.sha(raw_pdf), len(raw_pdf), 1, 1, False)
    reads = []

    def admit(folder_arg, pin, doc, vocabulary, resources):
        assert (folder_arg, doc, vocabulary, resources) == (
            folder, document, vocab, config.translation.resources)
        if pin != measurement_pin:
            raise ValueError("measurement pin differs")
        return measured

    def readmit(confirmed, pin, tex, assets, root, report):
        assert (confirmed, pin, tex, assets, root) == (
            composition.confirmed_input_digest, composition.composition_digest,
            composition.tex, composition.assets, workspace)
        if report != compilation_pin:
            raise ValueError("compilation pin differs")
        reads.append(report)
        return artifact

    def forbidden(*args, **kwargs):
        pytest.fail("recovery must not perform an effect or mutate translation authority")

    monkeypatch.setattr(translation_factory.supervision, "admit_measurement", admit)
    monkeypatch.setattr(translation_factory.supervision, "measure_supervised", forbidden)
    monkeypatch.setattr(translation_factory.supervision, "supervise_generation", forbidden)
    monkeypatch.setattr(compiler, "readmit", readmit)
    monkeypatch.setattr(compiler, "materialize", forbidden)
    from apps.bootstrap import provider_factory
    monkeypatch.setattr(provider_factory, "extract_mineru", forbidden)
    if getattr(request, "param", False) is not True:
        for name in ("reserve", "reserve_document", "retake", "confirm", "confirm_document",
                     "dispatch", "dispatch_document", "send_once", "_write"):
            monkeypatch.setattr(effect, name, forbidden)
    inputs = dict(capture_case=case, capture_receipt_pin=receipt_pin,
                  capture_aggregate=aggregate, capture_aggregate_pin=aggregate_pin,
                  vocabulary_json=vocab, measurement_folder=folder, measurement_pin=measurement_pin,
                  mandates=mandates, composition_pin=composition.composition_digest,
                  compilation_workspace=workspace, compilation_pin=compilation_pin,
                  scientific_problems=document.scientific_problems)
    return config, source, inputs, artifact, reads, calls, tuple(reservations)


def test_configured_pdf_recovery_and_delivery(configured_recovery_subject, tmp_path):
    from apps.bootstrap.document_pipeline import recover_configured_pdf

    config, source, inputs, artifact, reads, calls, _ = configured_recovery_subject
    before = _authority_snapshot()
    recovered = recover_configured_pdf(config, source, **inputs)
    assert recovered.artifact == artifact
    destination = tmp_path / "translated.pdf"
    delivered = recover_configured_pdf(config, source, **inputs, destination=destination)
    assert delivered.artifact.pdf == destination
    assert destination.read_bytes() == artifact.pdf.read_bytes()
    assert delivered.scientific_problems == recovered.scientific_problems == ("synthetic finding",)
    assert delivered.confirmed_input_digest == recovered.confirmed_input_digest
    assert delivered.composition_digest == recovered.composition_digest == inputs["composition_pin"]
    stat = destination.stat()
    assert recover_configured_pdf(config, source, **inputs, destination=destination) == delivered
    assert destination.stat().st_mtime_ns == stat.st_mtime_ns
    assert _authority_snapshot() == before and len(reads) == 3 and len(calls) == 2


@pytest.mark.parametrize("fault", ["extract_provider", "extract_profile", "translate_profile",
                                  "source", "receipt", "aggregate", "measurement",
                                  "mandate", "composition", "compilation", "missing_receipt",
                                  "destination_overlap"])
def test_configured_pdf_rejects_inconsistent_subject(configured_recovery_subject, tmp_path, fault):
    from apps.bootstrap.document_pipeline import recover_configured_pdf
    from apps.bootstrap.extraction_config import ExtractionProviderId

    config, source, inputs, artifact, reads, calls, reservations = configured_recovery_subject
    destination = tmp_path / "translated.pdf"
    if fault == "extract_provider":
        config = replace(config, extraction=replace(config.extraction, provider_id=ExtractionProviderId.PYMUPDF))
    elif fault == "extract_profile":
        config = replace(config, extraction=replace(config.extraction, profile="unadmitted"))
    elif fault == "translate_profile":
        config = replace(config, translation=replace(config.translation, profile="unadmitted"))
    elif fault == "source":
        source += b"changed"
    elif fault in ("receipt", "aggregate", "measurement", "composition", "compilation"):
        keys = {"receipt": "capture_receipt_pin", "aggregate": "capture_aggregate_pin",
                "measurement": "measurement_pin", "composition": "composition_pin",
                "compilation": "compilation_pin"}
        inputs[keys[fault]] = "0" * 64
    elif fault == "mandate":
        mandates = inputs["mandates"]
        inputs["mandates"] = ((mandates[0][0], "0" * 64), *mandates[1:])
    elif fault == "missing_receipt":
        (reservations[-1][0].directory / "receipt.json").unlink()
    else:
        destination = artifact.pdf.parent / "unexpected.pdf"
    before = _authority_snapshot()
    with pytest.raises((ValueError, RuntimeError, OSError)):
        recover_configured_pdf(config, source, **inputs, destination=destination)
    assert not destination.exists() and _authority_snapshot() == before
    assert len(reads) == (1 if fault == "destination_overlap" else 0)
    assert len(calls) == 2


def test_configured_pdf_stage_sequence(configured_recovery_subject, tmp_path, monkeypatch):
    from apps.bootstrap import document_pipeline as pipeline, provider_factory, translation_factory
    from infra.adapters import miktex_compiler as compiler
    from infra.adapters.mineru_execution import MinerUInvocation

    config, source, inputs, artifact, reads, calls, _ = configured_recovery_subject
    config = replace(config, compiler=tmp_path / "pdflatex.exe")
    document = prep.prepare_capture_document(
        inputs["capture_case"], source, inputs["capture_aggregate"],
        expected_receipt_sha256=inputs["capture_receipt_pin"],
        expected_aggregate_sha256=inputs["capture_aggregate_pin"],
        scientific_problems=inputs["scientific_problems"])
    vocab, folder, pin, mandates = (inputs[k] for k in (
        "vocabulary_json", "measurement_folder", "measurement_pin", "mandates"))
    measured = translation_factory.supervision.admit_measurement(
        folder, pin, document, vocab, config.translation.resources)
    restored = effect.recover_document(document, measured, vocab, mandates)
    invocation = MinerUInvocation(tmp_path / "fresh-capture", tmp_path / "preflight",
                                  "c" * 64, True, True, True, True)
    generation, workspace = tmp_path / "fresh-generation", tmp_path / "fresh-compilation"
    measure_mandate, measure_pin = b"synthetic measurement mandate", "d" * 64
    events = []

    def extract(resources, received, data):
        assert (resources, received, data) == (config.extraction.resources, invocation, source)
        events.append("extract")
        return document.evidence

    def measure(doc, vocabulary, resources, received_folder, mandate, mandate_pin):
        assert (doc, vocabulary, resources, received_folder, mandate, mandate_pin) == (
            document, vocab, config.translation.resources, folder, measure_mandate, measure_pin)
        events.append("measure")
        return measured

    def generate(received_config, doc, vocabulary, received_folder, received_pin,
                 received_mandates, generation_folder, *, selection):
        assert (received_config, doc, vocabulary, received_folder, received_pin,
                received_mandates, generation_folder, selection) == (
            config.translation, document, vocab, folder, pin, mandates, generation, None)
        events.append("generate")
        return restored

    def materialize(confirmed, composition_pin, tex, assets, root, binary):
        assert (confirmed, composition_pin, tex, assets, root, binary) == (
            composition.confirmed_input_digest, composition.composition_digest,
            composition.tex, composition.assets, workspace, config.compiler)
        events.append("compile")
        return artifact

    monkeypatch.setattr(provider_factory, "extract_mineru", extract)
    monkeypatch.setattr(translation_factory.supervision, "measure_supervised", measure)
    monkeypatch.setattr(translation_factory, "translate_native_document", generate)
    monkeypatch.setattr(compiler, "materialize", materialize)
    before = _authority_snapshot()
    prepared = pipeline.prepare_configured_pdf(
        config, source, invocation=invocation, scientific_problems=document.scientific_problems)
    assert prepared == document and events == ["extract"]
    with monkeypatch.context() as guard:
        guard.setattr("infra.adapters.mineru_middle._MAX_VISUAL_PIXELS", 271)
        with pytest.raises(EvidenceError, match="oversized visual"):
            pipeline.measure_configured_pdf(config, prepared, vocab, folder, measure_mandate, measure_pin)
        with pytest.raises(EvidenceError, match="oversized visual"):
            pipeline.translate_configured_pdf(config, prepared, vocab, folder, pin, mandates, generation)
        assert events == ["extract"]
    assert pipeline.measure_configured_pdf(config, prepared, vocab, folder,
                                           measure_mandate, measure_pin) == measured
    assert events == ["extract", "measure"]
    assert pipeline.translate_configured_pdf(config, prepared, vocab, folder, pin,
                                             mandates, generation) == restored
    assert events == ["extract", "measure", "generate"]
    composition = pipeline.compose_configured_pdf(config, prepared, vocab, folder, pin, mandates)
    assert composition.composition_digest == inputs["composition_pin"]
    assert events == ["extract", "measure", "generate"]
    result = pipeline.compile_configured_pdf(config, composition, inputs["composition_pin"],
                                              workspace, execution_authorized=True)
    assert result.artifact == artifact and result.scientific_problems == document.scientific_problems
    assert result.confirmed_input_digest == composition.confirmed_input_digest
    assert events == ["extract", "measure", "generate", "compile"]
    assert not reads and len(calls) == 2 and _authority_snapshot() == before
    assert not any(p.exists() for p in (invocation.output, generation, workspace))


@pytest.mark.parametrize("fault", ["prepare_config", "layout", "measure_profile", "translate_profile",
                                  "compose_profile", "compile_config", "compiler_missing",
                                  "compile_unauthorized", "composition_pin"])
def test_configured_pdf_stages_fail_before_effect(configured_recovery_subject, tmp_path, monkeypatch, fault):
    from apps.bootstrap import document_pipeline as pipeline, translation_factory
    from infra.adapters.mineru_execution import MinerUInvocation

    config, source, inputs, _, reads, calls, _ = configured_recovery_subject
    document = prep.prepare_capture_document(
        inputs["capture_case"], source, inputs["capture_aggregate"],
        expected_receipt_sha256=inputs["capture_receipt_pin"],
        expected_aggregate_sha256=inputs["capture_aggregate_pin"],
        scientific_problems=inputs["scientific_problems"])
    vocab, folder, pin, mandates = (inputs[k] for k in (
        "vocabulary_json", "measurement_folder", "measurement_pin", "mandates"))
    composition = pipeline.compose_configured_pdf(config, document, vocab, folder, pin, mandates)

    def forbidden(*args, **kwargs):
        pytest.fail("incompatible stage entered native generation")

    monkeypatch.setattr(translation_factory, "translate_native_document", forbidden)
    before = _authority_snapshot()
    if fault == "layout":
        monkeypatch.setattr(translation_factory, "measure_native_document", forbidden)
        bad = replace(document.evidence.blocks[0], reported_anchor="unsupported")
        invalid = replace(document, evidence=replace(document.evidence, blocks=(bad, *document.evidence.blocks[1:])))
        with pytest.raises(ValueError, match="unsupported locator"):
            pipeline.measure_configured_pdf(config, invalid, vocab, folder, b"", pin)
        with pytest.raises(ValueError, match="unsupported locator"):
            pipeline.translate_configured_pdf(config, invalid, vocab, folder, pin, mandates, tmp_path)
    elif fault == "prepare_config":
        bad = replace(config, translation=replace(config.translation, profile="unadmitted"))
        invocation = MinerUInvocation(tmp_path / "capture-new", tmp_path / "preflight",
                                      "c" * 64, True, True, True, True)
        with pytest.raises(ValueError, match="unsupported translation provider/profile"):
            pipeline.prepare_configured_pdf(bad, source, invocation=invocation)
    elif fault in ("measure_profile", "translate_profile", "compose_profile"):
        bad_document = replace(document, evidence=replace(document.evidence, profile="unadmitted"))
        with pytest.raises(ValueError, match="document extraction profile differs"):
            if fault == "measure_profile":
                pipeline.measure_configured_pdf(config, bad_document, vocab, folder, b"", pin)
            elif fault == "translate_profile":
                pipeline.translate_configured_pdf(config, bad_document, vocab, folder, pin,
                                                  mandates, tmp_path / "generation-new")
            else:
                pipeline.compose_configured_pdf(config, bad_document, vocab, folder, pin, mandates)
    else:
        if fault != "compiler_missing":
            config = replace(config, compiler=tmp_path / "pdflatex.exe")
        if fault == "compile_config":
            config = replace(config, translation=replace(config.translation, profile="unadmitted"))
        reason = {"compile_config": "unsupported translation provider/profile",
                  "compiler_missing": "explicit compiler configuration required",
                  "compile_unauthorized": "compilation authorization required",
                  "composition_pin": "composition pin differs"}[fault]
        with pytest.raises(ValueError, match=reason):
            pipeline.compile_configured_pdf(
                config, composition,
                "0" * 64 if fault == "composition_pin" else inputs["composition_pin"],
                tmp_path / "compilation-new", execution_authorized=fault != "compile_unauthorized")
    assert not reads and len(calls) == 2 and _authority_snapshot() == before
    assert not any((tmp_path / name).exists() for name in ("capture-new", "generation-new", "compilation-new"))


@pytest.mark.parametrize("subject", ["capture_case", "measurement_folder"])
def test_configured_pdf_delivery_protects_input_evidence(configured_recovery_subject, subject):
    from apps.bootstrap.document_pipeline import recover_configured_pdf

    config, source, inputs, _, reads, calls, _ = configured_recovery_subject
    root = inputs[subject]
    root.mkdir(exist_ok=True)
    destination = root / "unexpected.pdf"
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    authority = _authority_snapshot()
    with pytest.raises(ValueError, match="PDF destination overlaps input evidence"):
        recover_configured_pdf(config, source, **inputs, destination=destination)
    assert not destination.exists()
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before
    assert not reads and len(calls) == 2 and _authority_snapshot() == authority


_UNCERTAINTY_TIME = datetime(2026, 12, 15, 20, 0, tzinfo=timezone.utc)


def _uncertainty_args(document, measured, vocab, mandates, config, monkeypatch):
    from apps.bootstrap import translation_factory as factory

    monkeypatch.setattr(factory.supervision, "admit_measurement", lambda *a: measured)

    def forbidden(*args, **kwargs):
        pytest.fail("uncertainty observation entered a native effect")

    monkeypatch.setattr(factory.supervision, "measure_supervised", forbidden)
    monkeypatch.setattr(factory.supervision, "supervise_generation", forbidden)
    monkeypatch.setattr(effect, "send_once", forbidden)
    return config, document, vocab, config.resources.binroot / "measure", "a" * 64, mandates


def _record_uncertainties(args, observed_at=_UNCERTAINTY_TIME, threshold=60):
    from apps.bootstrap import translation_factory as factory

    return factory.record_native_uncertainties(
        *args, observed_at=observed_at, escalate_after_seconds=threshold)


def test_uncertainty_first_detection_reentry_and_threshold(configured_translation, monkeypatch):
    from apps.bootstrap import translation_factory as factory

    document, _, measured, vocab, requests, mandates, config = configured_translation
    reservation = effect.reserve(requests[0], *mandates[0])
    args = _uncertainty_args(document, measured, vocab, mandates, config, monkeypatch)
    before = _authority_snapshot()
    rows = factory.recover_native_document(*args)
    assert tuple(r.state for r in rows) == ("UNKNOWN", "UNRESERVED", "UNRESERVED")
    assert _authority_snapshot() == before
    recorded = _record_uncertainties(args)
    assert tuple(r.translation for r in recorded) == rows
    first = recorded[0]
    assert first.attempt == "initial" and first.mandate_pin == mandates[0][1]
    assert first.first_detected_at == _UNCERTAINTY_TIME and first.custody_verified is True
    assert not any(r.escalation_due for r in recorded)
    assert all(r.first_detected_at is None and r.custody_verified is None for r in recorded[1:])
    record = reservation.directory / "uncertainty.json"
    assert record.read_bytes() == effect._json({
        "contract": "r5.t2.uncertainty.v1", "attempt": "initial",
        **effect._binding(requests[0], mandates[0][0]),
        "first_detected_at": _UNCERTAINTY_TIME.isoformat(), "custody_verified": True})
    after = _authority_snapshot()
    assert len(after) == len(before) + 1 and all(after[k] == v for k, v in before.items())
    assert not _record_uncertainties(args, _UNCERTAINTY_TIME + timedelta(seconds=59))[0].escalation_due
    later = _record_uncertainties(args, _UNCERTAINTY_TIME + timedelta(seconds=60))[0]
    assert later == replace(first, escalation_due=True)
    assert _authority_snapshot() == after
    with pytest.raises(FileExistsError):
        effect.reserve(requests[0], *mandates[0])


def test_uncertainty_partial_reservation_is_not_verified(configured_translation, monkeypatch):
    document, _, measured, vocab, requests, mandates, config = configured_translation
    folder = effect._location(requests[1])
    folder.mkdir(parents=True)
    (folder / "mandate.json").write_bytes(mandates[1][0])
    args = _uncertainty_args(document, measured, vocab, mandates, config, monkeypatch)
    before = _authority_snapshot()
    rows = _record_uncertainties(args, threshold=0)
    assert tuple(r.translation.state for r in rows) == ("UNRESERVED", "UNKNOWN", "UNRESERVED")
    assert rows[1].first_detected_at == _UNCERTAINTY_TIME
    assert rows[1].evidence == "INCOMPLETE_RESERVATION"
    assert rows[1].custody_verified is False and rows[1].escalation_due
    assert not rows[0].escalation_due and not rows[2].escalation_due
    after = _authority_snapshot()
    assert len(after) == len(before) + 1 and all(after[k] == v for k, v in before.items())
    assert not effect._location(requests[0]).exists() and not effect._location(requests[2]).exists()


def test_unknown_observations_never_grant_permission(reserved_document, tmp_path, monkeypatch):
    document, _, measured, vocab, reservations, _ = reserved_document
    mandates = tuple((r.mandate, pin) for r, pin in reservations)
    args = _uncertainty_args(document, measured, vocab, mandates, _recovery_config(tmp_path), monkeypatch)
    for reservation, _ in reservations[1:]:
        (reservation.directory / "ENTRY.json").write_bytes(effect._entered(reservation.request, reservation.mandate))
    last = reservations[-1][0]
    marker = last.directory / "STARTED.json"
    marker.write_bytes(effect._json({"state": "STARTED", **effect._binding(last.request, last.mandate)}))
    rows = _record_uncertainties(args, threshold=0)
    assert [row.evidence for row in rows] == ["RESERVED_ONLY", "ENTERED", "STARTED"]
    assert all(row.translation.state == "UNKNOWN" and row.escalation_due for row in rows)
    marker.write_bytes(b"invalid")
    invalid = _record_uncertainties(args, threshold=0)[-1]
    assert invalid.translation.state == "UNKNOWN" and invalid.evidence == "INVALID_EVIDENCE"


def test_uncertainty_preserved_after_confirmed_recovery(reserved_document, tmp_path, monkeypatch):
    document, _, measured, vocab, reservations, _ = reserved_document
    observed, calls = _observe_document(reserved_document, monkeypatch)
    mandates = tuple((r.mandate, pin) for r, pin in reservations)
    args = _uncertainty_args(document, measured, vocab, mandates, _recovery_config(tmp_path), monkeypatch)
    first = _record_uncertainties(args, threshold=0)
    assert all(r.translation.state == "UNKNOWN" and r.escalation_due for r in first)
    records = tuple((r.directory / "uncertainty.json").read_bytes() for r, _ in reservations)
    restored = effect.confirm_document(document, measured, vocab, reservations, observed, _synthetic_closure())
    before = _authority_snapshot()
    later = _record_uncertainties(args, _UNCERTAINTY_TIME + timedelta(hours=1))
    assert tuple(r.translation.state for r in later) == ("RECOVERED",) * 3
    assert tuple(r.translation.restored for r in later) == restored
    assert all(r.first_detected_at == _UNCERTAINTY_TIME and not r.escalation_due for r in later)
    assert tuple((r.directory / "uncertainty.json").read_bytes() for r, _ in reservations) == records
    assert _authority_snapshot() == before and len(calls) == 3


def test_uncertainty_separate_retake_and_blocked_selection(configured_translation, monkeypatch):
    document, _, measured, vocab, requests, mandates, config = configured_translation
    request = requests[0]
    initial = effect.reserve(request, *mandates[0])
    args = _uncertainty_args(document, measured, vocab, mandates, config, monkeypatch)
    _record_uncertainties(args)
    original = (initial.directory / "uncertainty.json").read_bytes()
    proof = effect._json({"state": "NOT_STARTED", "phase": "PRE_JOB", "cause": "RAM guard",
                          "job_created": False, "worker_launch_attempted": False,
                          "available_ram": 1, "required_ram": 2,
                          **effect._binding(request, initial.mandate)})
    effect.close_not_started(initial, proof, prep.sha(proof))
    mandate = effect._json(effect.retake_mandate_fields(request, prep.sha(proof)))
    newer = ((mandate, prep.sha(mandate)), *mandates[1:])
    selected = (*args[:-1], newer)
    before = _authority_snapshot()
    row = _record_uncertainties(selected)[0]
    assert row.translation.state == "NOT_STARTED" and not row.escalation_due
    assert row.first_detected_at is None and _authority_snapshot() == before
    retake = effect.retake(request, mandate, prep.sha(mandate), 2)
    moment = _UNCERTAINTY_TIME + timedelta(seconds=1)
    row = _record_uncertainties(selected, moment)[0]
    assert row.attempt == "retake" and row.mandate_pin == prep.sha(mandate)
    assert row.first_detected_at == moment and row.custody_verified is True
    assert (retake.directory / "uncertainty.json").is_file()
    assert (initial.directory / "uncertainty.json").read_bytes() == original
    before = _authority_snapshot()
    blocked = _record_uncertainties(args, moment)[0]
    assert blocked.translation.state == "BLOCKED" and blocked.escalation_due
    assert _authority_snapshot() == before


@pytest.mark.parametrize("fault", ["naive", "backwards", "threshold", "corrupt",
                                  "binding", "mandate", "custody"])
def test_uncertainty_rejects_invalid_observations(configured_translation, monkeypatch, fault):
    document, _, measured, vocab, requests, mandates, config = configured_translation
    reservation = effect.reserve(requests[0], *mandates[0])
    args = _uncertainty_args(document, measured, vocab, mandates, config, monkeypatch)
    moment, threshold = _UNCERTAINTY_TIME, 60
    if fault in ("backwards", "corrupt", "binding"):
        _record_uncertainties(args)
        path = reservation.directory / "uncertainty.json"
        if fault == "backwards":
            moment -= timedelta(seconds=1)
        elif fault == "corrupt":
            path.write_bytes(b"{")
        else:
            record = json.loads(path.read_bytes())
            record["effect"] = "0" * 64
            path.write_bytes(effect._json(record))
    elif fault == "naive":
        moment = moment.replace(tzinfo=None)
    elif fault == "threshold":
        threshold = True
    elif fault == "mandate":
        args = (*args[:-1], (*mandates[:-1], (mandates[-1][0], "0" * 64)))
    else:
        (reservation.directory / "request.json").write_bytes(b"contradiction")
    before = _authority_snapshot()
    with pytest.raises(ValueError):
        _record_uncertainties(args, moment, threshold)
    assert _authority_snapshot() == before


@pytest.mark.parametrize("configured_recovery_subject", [True], indirect=True)
@pytest.mark.parametrize("interrupted", [False, True, "retake", "coverage", "pause", "serial", "tamper", "low", "lost", "pinned", "pressure", "signal", "reconcile", "compilation", "delivery", "kill", "ctrl_c", "twice"])
def test_common_operation_start_reentry_and_uncertainty(
        configured_recovery_subject, tmp_path, monkeypatch, interrupted):
    from shutil import copytree
    from apps.bootstrap import document_pipeline as pipeline, provider_factory, translation_factory as factory
    from infra.adapters import miktex_compiler as compiler

    config, source, inputs, original, _, _, _ = configured_recovery_subject
    document = prep.prepare_capture_document(
        inputs["capture_case"], source, inputs["capture_aggregate"],
        expected_receipt_sha256=inputs["capture_receipt_pin"],
        expected_aggregate_sha256=inputs["capture_aggregate_pin"],
        scientific_problems=inputs["scientific_problems"])
    vocab = inputs["vocabulary_json"]
    measured = factory.supervision.admit_measurement(
        inputs["measurement_folder"], inputs["measurement_pin"], document, vocab, config.translation.resources)
    # Keep the original confirmed fixture separate from this fresh operation.
    batched = interrupted in ("pause", "serial", "tamper", "low", "lost", "pinned", "pressure", "signal", "reconcile", "kill", "ctrl_c", "twice")
    if batched:
        # Exercise real token planning even for a two-request test document.
        monkeypatch.setattr(pipeline, "_BATCH_TOKENS", max(json.loads(r[1])["input_tokens"] for r in measured))
    home = tmp_path / "operation-home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    resources = tmp_path / "resources"
    config = replace(config, compiler=resources / "pdflatex.exe",
        extraction=replace(config.extraction, resources=replace(
            config.extraction.resources, venv=resources / "venv", model_root=resources / "mineru")),
        translation=replace(config.translation, resources=replace(
            config.translation.resources, binroot=resources / "bin",
            model=Path(effect._model()), runtime_manifest=resources / "manifest.json")))
    work, destination = tmp_path / "operation", tmp_path / "ordinary.pdf"
    events = []
    objectives = prep.prepare_document_objectives(document)
    closure = _synthetic_closure()
    generation_report = b'{"synthetic":"normal closed generation"}'
    measurement_report = b'{"synthetic":"normal closed measurement"}'
    compilation_report = b'{"synthetic":"normal closed compilation"}'
    raw_pdf = original.pdf.read_bytes()
    observed = []
    reserved = []
    compiled = []
    real_confirm = effect.confirm_document
    from types import SimpleNamespace
    ram = [32 * factory.host.GIB]
    monkeypatch.setattr(factory.supervision.shutil, "disk_usage",
                        lambda path: SimpleNamespace(free=50 * factory.host.GIB))
    monkeypatch.setattr(factory.host, "require_host", lambda: None)
    monkeypatch.setattr(factory.host, "memory", lambda: (ram[0], 16 * factory.host.GIB))

    def probe(resources_arg, data, folder, **declarations):
        assert resources_arg == config.extraction.resources and data == source
        assert folder == work / "preflight" and all(declarations.values())
        events.append("preflight")
        folder.mkdir()
        report = folder / "r5_native_summary.json"
        report.write_bytes(b"synthetic preflight")
        return prep.sha(report.read_bytes())

    def extract(resources_arg, invocation, data):
        assert resources_arg == config.extraction.resources and data == source
        assert invocation.output == work / "capture" and invocation.preflight == work / "preflight"
        assert invocation.expected_preflight_sha256 == prep.sha(b"synthetic preflight")
        events.append("capture")
        invocation.output.mkdir()
        copytree(inputs["capture_case"], invocation.output / "document")
        (invocation.output / "r5_native_summary.json").write_bytes(inputs["capture_aggregate"].read_bytes())
        return document.evidence

    def measure(doc, vocabulary, resources_arg, folder, mandate, pin):
        assert (doc, vocabulary, resources_arg, folder) == (
            document, vocab, config.translation.resources, work / "measurement")
        factory.supervision._admit_mandate(
            factory.supervision.measurement_request(doc, vocabulary, resources_arg), mandate, pin)
        events.append("measurement")
        folder.mkdir()
        (folder / "supervision.json").write_bytes(measurement_report)
        return measured

    def admit(folder, pin, doc, vocabulary, resources_arg):
        assert (folder, pin, doc, vocabulary, resources_arg) == (
            work / "measurement", prep.sha(measurement_report), document, vocab, config.translation.resources)
        assert (folder / "supervision.json").read_bytes() == measurement_report
        return measured

    def next_folder():
        if interrupted == "twice" and reserved:
            return work / ("generation.000001" if len(reserved) == 3 else f"generation.r{len(reserved)}")
        if not reserved:
            return work / "generation"
        return work / ("generation.000001.r1" if len(reserved) == 2 else "generation.000001")

    def validate(folder, measurement, resources_arg, candidates):
        # Simulate RAM dropping after successful admission but before Job creation.
        if ((interrupted == "retake" and not (work / "generation.not-started.json").exists())
                or (interrupted == "low" and reserved and not (work / "generation.000001.not-started.json").exists())):
            ram[0] = factory.host.GIB
        assert folder == next_folder()
        assert measurement == work / "measurement"
        assert resources_arg == config.translation.resources and len(candidates) == len(objectives)
        assert not folder.exists()

    def supervise(resources_arg, doc, measurements, vocabulary, reservations,
                  measurement, measurement_pin, folder, *, selection, cancel=None):
        assert (resources_arg, doc, measurements, vocabulary, measurement, measurement_pin, folder, selection) == (
            config.translation.resources, document, measured, vocab, work / "measurement",
            prep.sha(measurement_report), next_folder(),
            tuple(effect.effect_digest(r.request) for r, _ in reservations) if batched else None)
        events.append("generation")
        assert all((r.directory.name == "retake") == (interrupted == "retake" or (interrupted == "low" and bool(reserved)))
                   for r, _ in reservations)
        folder.mkdir()
        indices = effect._selected_indices(effect.authority_requests(doc, measurements, vocabulary), selection)
        texts = ("Dados {v0} y {v1}, siga.", "Leyenda")
        streams = tuple(effect_fixture.stream(
            (r.request, r.mandate, pin, measured[i][0], objectives[i]), texts[i])
            for (r, pin), i in zip(reservations, indices, strict=True))
        transports, calls = _observe_document(
            (doc, objectives, measurements, vocabulary, reservations, streams), monkeypatch, selection=selection)
        assert len(calls) == len(reservations)
        observed.extend(transports)
        reserved.extend(reservations)
        if interrupted == "pressure" and len(reserved) == 1:
            ram[0] = factory.supervision.server.RAM_INITIAL - 1
        if ((interrupted in ("kill", "ctrl_c") and len(reserved) == 2)
                or (interrupted == "twice" and len(reserved) < 3)):
            sup = factory.supervision
            raw = sup._canonical({"measurement": str(measurement), "measurement_pin": measurement_pin,
                "effects": [{"candidate": r.request.digest, "mandate": pin} for r, pin in reservations],
                "selection": selection, "code": sup._pins(), "contract": "r5.t2.generation.v2"})
            gate = {"job_name": "synthetic", "launcher_pid": 101, "mode": "capture",
                    "helper_sha256": sup._pins()["apps/lab/r5_t2_supervision.py"]}
            (folder / "request.json").write_bytes(raw)
            (folder / "job_assigned.json").write_bytes(sup._canonical(gate))
            (work / ("admission." + folder.name + ".json")).write_bytes(
                sup._canonical({"stage": folder.name, "request": prep.sha(raw), "gate": gate}))
            if interrupted in ("kill", "twice"):
                raise OSError("parent killed")
            assert cancel and cancel()
            (folder / "supervision.json").write_bytes(sup._canonical({
                "status": "INTERRUPTED", "job_closed": True, "errors": ["generation interrupted"]}))
            raise sup.BatchInterrupted("generation interrupted")
        if interrupted == "lost" and len(reserved) == 2:
            raise OSError("lost worker before closure")
        (folder / "supervision.json").write_bytes(generation_report)
        return (), transports, closure

    def confirm(*args, **kwargs):
        initial = "generation.r2" if interrupted == "twice" else "generation"
        assert (work / (initial + ".confirmed.json")).is_file()
        if (interrupted is True or (interrupted in ("pinned", "reconcile") and len(reserved) == 1)) and not kwargs.get("allow_existing", False):
            raise OSError("synthetic interruption before receipt confirmation")
        return real_confirm(*args, **kwargs)

    def reconcile(translation, doc, vocabulary, measurement, pin, mandates, folder, generation_pin, *, selection, batch):
        assert (translation, doc, vocabulary, measurement, pin, folder, generation_pin, selection) == (
            config.translation, document, vocab, work / "measurement", prep.sha(measurement_report),
            work / "generation", prep.sha(generation_report),
            (effect.effect_digest(reserved[0][0].request),) if batched else None)
        assert batch == (range(1) if batched else None)
        assert len(mandates) == len(measured)
        assert mandates[:len(reserved)] == tuple((r.mandate, p) for r, p in reserved)
        events.append("reconciliation")
        return real_confirm(doc, measured, vocabulary, tuple(reserved), tuple(observed), closure,
                            allow_existing=True, selection=selection)

    def materialize(confirmed, composition, tex, assets, root, binary):
        assert root == work / "compilation" and binary == config.compiler
        events.append("compilation")
        root.mkdir()
        target = root / "document.pdf"
        target.write_bytes(raw_pdf)
        (root / "supervision.json").write_bytes(compilation_report)
        artifact = replace(original, pdf=target)
        compiled.append((confirmed, composition, tex, assets, artifact))
        return artifact

    def readmit(confirmed, composition, tex, assets, root, pin):
        assert root == work / "compilation" and pin == prep.sha(compilation_report)
        assert (confirmed, composition, tex, assets) == compiled[0][:4]
        return compiled[0][4]

    monkeypatch.setattr(pipeline, "preflight_mineru", probe)
    monkeypatch.setattr(provider_factory, "extract_mineru", extract)
    monkeypatch.setattr(factory.supervision, "measure_supervised", measure)
    monkeypatch.setattr(factory.supervision, "admit_measurement", admit)
    monkeypatch.setattr(factory.supervision, "validate_generation_folder", validate)
    monkeypatch.setattr(factory.supervision, "supervise_generation", supervise)
    monkeypatch.setattr(factory.session, "verify_observations", lambda *a, **kw: None)
    monkeypatch.setattr(effect, "confirm_document", confirm)
    monkeypatch.setattr(factory, "reconcile_native_document", reconcile)
    monkeypatch.setattr(compiler, "materialize", materialize)
    monkeypatch.setattr(compiler, "readmit", readmit)
    kwargs = dict(digital_layer_declared_reliable=True, offline_confirmed=False,
                  personal_use_license_confirmed=True, scientific_problems=document.scientific_problems,
                  observed_at=_UNCERTAINTY_TIME, escalate_after_seconds=0)

    monkeypatch.setattr(factory.supervision, "require_job_gone", lambda name: None)

    def run(mode, authorized=False, *, reconcile_only=False, restart=False):
        progress = []

        def pause():
            if interrupted == "ctrl_c":
                return len(reserved) == 2
            if interrupted == "signal":
                return bool(reserved)
            return progress[-1][0] == interrupted

        def observe(stage, count, total):
            progress.append((stage, count, total))
            if mode == "status":
                raise OSError("display closed")

        from unittest.mock import patch

        with patch.object(pipeline, "validate_mineru_visuals", wraps=pipeline.validate_mineru_visuals) as check:
            result = pipeline.run_configured_pdf(
                config, source, vocab, work, destination, mode=mode, execution_authorized=authorized,
                progress=observe, reconcile_only=reconcile_only, restart_batch=restart,
                pause_requested=pause if (interrupted == "ctrl_c" and mode == "resume" and not restart) or mode == "start" and interrupted in ("signal", "compilation", "delivery") else None,
                one_batch=batched and not restart and not reconcile_only and interrupted not in ("serial", "pressure", "signal", "reconcile")
                and mode != "status", **kwargs)
        assert progress[0] == ("preflight", 0, 0)
        assert result.progress_failed == (mode == "status")
        assert all(0 <= count <= total for _, count, total in progress)
        assert all(seconds >= 0 for _, seconds in result.stage_seconds)
        if mode != "status" and result.state == "DELIVERED":
            assert progress[-1][0] == "delivery" and progress[-1][1] == progress[-1][2] > 0
        if result.stage in ("measurement", "generation", "compilation", "delivery"):
            check.assert_called_once_with(document.evidence)
        return result

    with pytest.raises(ValueError, match="authorization"):
        run("start")
    assert not work.exists() and not events
    if interrupted is False:
        with pytest.raises(ValueError, match="unsupported font size"):
            pipeline.run_configured_pdf(
                replace(config, font_size=9), source, vocab, work, destination,
                mode="start", execution_authorized=True, **kwargs)
        with monkeypatch.context() as patch:
            from types import SimpleNamespace
            stat = Path.stat

            def other_volume(path, *args, **kw):
                info = stat(path, *args, **kw)
                if path == home and not args and not kw:
                    return SimpleNamespace(st_dev=info.st_dev + 1, st_mode=info.st_mode)
                return info

            patch.setattr(Path, "stat", other_volume)
            with pytest.raises(RuntimeError, match="generation volume differs"):
                run("start", True)
        assert not work.exists() and not (home / effect.ROOT_NAME).exists() and not events
    if interrupted == "coverage":
        from unittest.mock import patch
        with patch.object(pipeline, "inspect_capture", side_effect=RuntimeError("private text")):
            failed = run("start", True)
            assert (failed.stage, failed.state, failed.coverage.state) == ("capture", "BLOCKED", "FAILED")
            assert "private text" not in failed.reason
            assert (work / "capture.confirmed.json").exists()
            assert not (work / "measurement").exists()
            assert events == ["preflight", "capture"]
        ready = run("status")
        assert (ready.state, ready.stage, ready.coverage.state) == ("READY", "measurement", "OBSERVED")
        assert events == ["preflight", "capture"]
        first = run("resume", True)
        assert ready.coverage == first.coverage
    else:
        first = run("start", True)
    assert first.coverage == pipeline.inspect_capture(document.evidence)
    assert first.coverage.state == "OBSERVED" and first.coverage.notices
    assert b"coverage" not in (work / "operation.json").read_bytes()
    expected = ["preflight", "capture", "measurement", "generation"]
    if interrupted == "twice":
        for _ in range(2):
            assert first.state == "BLOCKED", first.reason
            status = run("status")
            assert status.state == "UNKNOWN" and status.reason == "interrupted batch", status.reason
            assert [u.translation.state for u in status.uncertainties] == ["UNKNOWN", "UNRESERVED"]
            first = run("resume", True, restart=True)
        assert first.state == "READY" and not destination.exists(), first.reason
        assert [u.translation.state for u in first.uncertainties] == ["RECOVERED", "UNRESERVED"]
        assert len({r.directory for r, _ in reserved}) == 3
        assert len({r.request for r, _ in reserved}) == 1
        first = run("resume", True)
        expected.extend(["generation"] * 3)
    elif batched:
        if interrupted in ("pinned", "reconcile"):
            assert first.state == "BLOCKED" and run("status").state == "UNKNOWN"
            expected.append("reconciliation")
            if interrupted == "reconcile":
                for _ in range(2):
                    reviewed = run("resume", True, reconcile_only=True)
                    assert reviewed.state == "READY" and events == expected and not destination.exists()
                    assert [u.translation.state for u in reviewed.uncertainties] == ["RECOVERED", "UNRESERVED"]
        elif interrupted != "serial":
            assert first.state == "READY" and not destination.exists(), first
            assert [u.translation.state for u in first.uncertainties] == ["RECOVERED", "UNRESERVED"]
            assert events == expected
            before = _authority_snapshot()
            if interrupted == "signal":
                assert first.reason == "pause requested"
            # status reports durable progress, not the transient reason for stopping.
            assert run("status") == replace(first, reason="") and _authority_snapshot() == before
            if interrupted == "pause":
                with monkeypatch.context() as changed:
                    changed.setattr(pipeline, "_BATCH_TOKENS", 3060)
                    with pytest.raises(ValueError, match="subject differs"):
                        run("resume", True)
                assert events == expected and _authority_snapshot() == before
            if interrupted == "tamper":
                (work / "generation/supervision.json").write_bytes(b"changed")
                assert run("resume", True).state == "BLOCKED"
                assert events == expected and _authority_snapshot() == before
                return
            if interrupted == "pressure":
                assert first.reason == "generation RAM reserve guard"
                paused = run("resume", True)
                assert paused.state == "READY" and paused.reason == "generation RAM reserve guard"
                assert events == expected and _authority_snapshot() == before
                assert not any(work.glob("generation.000001*")) and run("status") == replace(first, reason="")
                ram[0] = 32 * factory.host.GIB
            if interrupted == "low":
                assert run("resume", True).state == "NOT_STARTED"
                assert run("status").state == "NOT_STARTED" and events == expected
                ram[0] = 32 * factory.host.GIB
        if interrupted != "serial":
            first = run("resume", True)
        expected.append("generation")
        if interrupted in ("kill", "ctrl_c"):
            assert first.state == ("BLOCKED" if interrupted == "kill" else "UNKNOWN"), first.reason
            for status in (run("status"), run("resume", True), run("resume", True, reconcile_only=True)):
                assert status.state == "UNKNOWN" and status.reason == "interrupted batch", status.reason
                assert [u.translation.state for u in status.uncertainties] == ["RECOVERED", "UNKNOWN"]
            saved = _authority_snapshot()
            with monkeypatch.context() as changed:
                def alive(name):
                    raise RuntimeError("job still present")
                changed.setattr(factory.supervision, "require_job_gone", alive)
                assert run("resume", True, restart=True).state == "BLOCKED"
            gate_path = work / "generation.000001/job_assigned.json"
            saved_gate = gate_path.read_bytes()
            gate_path.write_bytes(b"{}")
            assert run("resume", True, restart=True).state == "BLOCKED"
            gate_path.write_bytes(saved_gate)
            assert events == expected and _authority_snapshot() == saved
            retried = run("resume", True, restart=True)
            assert retried.state == "READY" and not destination.exists(), retried.reason
            assert all(u.translation.state == "RECOVERED" for u in retried.uncertainties)
            assert all(_authority_snapshot()[key] == value for key, value in saved.items())
            assert len(reserved) == 3 and reserved[1][0].request == reserved[2][0].request
            assert reserved[2][0].directory == reserved[1][0].directory / "restart.1"
            expected.append("generation")
            assert run("resume", True, restart=True).state == "READY" and events == expected
            first = run("resume", True)
        if interrupted == "lost":
            assert first.state == "BLOCKED" and not destination.exists()
            again = run("resume", True)
            assert [u.translation.state for u in again.uncertainties] == ["RECOVERED", "UNKNOWN"]
            assert again.state == "BLOCKED" and events == expected
            reviewed = run("resume", True, reconcile_only=True)
            assert reviewed.state == "BLOCKED" and events == expected
            assert reviewed.uncertainties[1].evidence == "TRANSPORT_PRESENT"
            assert all(_authority_snapshot()[key] == value for key, value in before.items())
            return
        assert len(reserved) == (3 if interrupted in ("kill", "ctrl_c") else 2) and reserved[0][0].directory != reserved[1][0].directory
    if interrupted == "retake":
        assert first.state == "NOT_STARTED" and not destination.exists(), first
        assert events == expected[:-1] and not (work / "generation").exists()
        assert (work / "generation.not-started.json").is_file()
        initial = _authority_snapshot()
        assert all(u.translation.state == "NOT_STARTED" for u in first.uncertainties)
        assert run("status").state == "NOT_STARTED"
        assert run("resume", True).state == "NOT_STARTED"
        assert _authority_snapshot() == initial and events == expected[:-1]
        ram[0] = 32 * factory.host.GIB
        first = run("resume", True)
        assert all(_authority_snapshot()[k] == v for k, v in initial.items())
    if interrupted is True:
        assert first.state == "BLOCKED" and not destination.exists(), first
        assert events == expected
        status = run("status")
        assert status.state == "UNKNOWN", status
        assert status.coverage == first.coverage
        assert all(u.first_detected_at == _UNCERTAINTY_TIME and u.escalation_due
                   for u in status.uncertainties)
        assert events == expected
        first = run("resume", True)
        expected.append("reconciliation")
    if interrupted in ("compilation", "delivery"):
        assert (first.state, first.stage, first.reason) == ("READY", interrupted, "pause requested")
        assert all(u.translation.state == "RECOVERED" for u in first.uncertainties)
        reviewed = run("resume", True, reconcile_only=True)
        assert reviewed.stage == interrupted and reviewed.state == "READY" and not destination.exists()
        assert events == expected + (["compilation"] if interrupted == "delivery" else [])
        first = run("resume", True)
    expected.append("compilation")
    assert first.state == "DELIVERED" and first.compiled.artifact.pdf == destination, first
    assert first.compiled.scientific_problems == document.scientific_problems
    assert events == expected and destination.read_bytes() == raw_pdf
    before = _authority_snapshot()
    stamp = destination.stat().st_mtime_ns
    assert run("resume", True) == first
    assert run("status") == first
    if interrupted == "coverage":
        with patch.object(pipeline, "inspect_capture", side_effect=ValueError("unavailable")):
            status = run("status")
            assert status.coverage.state == "FAILED"
            assert replace(status, coverage=first.coverage) == first
    assert events == expected and destination.stat().st_mtime_ns == stamp
    assert _authority_snapshot() == before
    with pytest.raises(ValueError, match="subject differs"):
        pipeline.run_configured_pdf(config, source + b"changed", vocab, work, destination,
                                    mode="resume", execution_authorized=True, **kwargs)
    # Removing only a synthetic marker is not permission to mint a new pin.
    (work / "measurement.confirmed.json").unlink()
    blocked = run("resume", True)
    assert blocked.state == "BLOCKED" and "retained confirmation pin" in blocked.reason
    assert events == expected and destination.read_bytes() == raw_pdf
    assert _authority_snapshot() == before


@pytest.mark.parametrize("styles,expected", [
    (("italic",), r"\textit{ahorristas}"),
    (("bold", "italic"), r"\textbf{\textit{ahorristas}}"),
    (("underline",), r"\underline{ahorristas}"),
    (("emphasis",), r"\emph{ahorristas}"),
])
def test_translated_style_and_repeated_superscript(captured, styles, expected):
    from core.compiler.rendering.document_latex import _unit

    evidence = _prepare_observed(captured).evidence
    first, *rest = evidence.blocks
    base = first.spans[0]
    word = replace(base, styles=styles, text="savers")
    mark = replace(base, locator=base.locator + "/a", styles=("superscript",), text="2")
    other = replace(mark, locator=base.locator + "/b")
    first = replace(first, spans=(word, mark, first.spans[2], other, first.spans[1]))
    document = prepare_observed_document(replace(evidence, blocks=(first, *rest)))
    obj = prep.prepare_document_objectives(document)[0]
    assert "{v0}savers{v1}{v2} and {v3}{v4}" in obj.user_message
    reply = "{v0}ahorristas{v1}{v2} y {v3}{v4}"
    result = restore_objective(obj, reply, obj.digest)
    tex = _unit(obj.unit, result, obj.digest, {s.locator: s.styles for s in first.spans if s.kind == "text"})
    assert tex.startswith(expected + r"\textsuperscript{2} y \textsuperscript{2}\(x^2\)")
    for bad in (reply.replace("ahorristas", ""), reply.replace("{v1}", ""),
                reply.replace("{v2}", "{v3}"), reply.replace("{v3}", "{v3}{v3}")):
        with pytest.raises(ProtectedUnitError):
            restore_objective(obj, bad, obj.digest)


def _overflow_document(document, middle):
    block = next(b for b in document.blocks if b.unit)
    unit = block.unit
    first, second, piece, fourth, last = unit.pieces
    piece = replace(piece, raw=middle, selection=replace(piece.selection, adjudicated=middle,
                                                         start=0, end=len(middle)))
    unit = replace(unit, pieces=(first, second, piece, fourth, last))
    return replace(document, blocks=(replace(block, unit=unit),))


def _ids(count):
    return [*prep.PREFIX, *([123] * (count-len(prep.PREFIX)-len(prep.SUFFIX))), *prep.SUFFIX]


def test_partition_exact_budget_and_recompose(document_measurements):
    doc, _, _, vocab = document_measurements
    doc = _overflow_document(doc, " is sufficient. Then take ")
    root, = prep.prepare_document_objectives(doc)
    rows = prep.measure_document(doc, vocab, lambda _: _ids(2048), lambda *_: None)
    assert len(rows) == 1 and "partition_v1" not in json.loads(rows[0][1])
    assert prep.prepare_document_requests(doc, rows, vocab) == (prep.prepare_request(root, *rows[0], vocab),)
    calls, saved = [], []

    def tokenize(prompt):
        calls.append(prompt)
        return _ids(2049 if len(calls) == 1 else 2048)

    rows = prep.measure_document(doc, vocab, tokenize, lambda *args: saved.append(args))
    assert len(calls) == 3 and len(saved) == 2 and tuple(x[1:] for x in saved) == rows
    assert len(effect.authority_requests(doc, rows, vocab)) == 2
    a, b = prep.measured_objectives(doc, rows)
    assert all("{v0}" in o.user_message and "{v1}" not in o.user_message for o in (a, b))
    restored = (restore_objective(a, "Dado {v0} es suficiente.", a.digest),
                restore_objective(b, "Entonces tome {v0}, continúe.", b.digest))
    result, = prep.recompose(doc, rows, restored)
    assert result == restore_objective(root, "Dado {v0} es suficiente. Entonces tome {v1}, continúe.", root.digest)
    for invalid in (rows[:1], rows[::-1], rows*2, (rows[0], rows[0])):
        with pytest.raises(ProtectedUnitError):
            prep.prepare_document_requests(doc, invalid, vocab)
    with pytest.raises(ProtectedUnitError):
        prep.recompose(doc, rows, restored[::-1])
    with pytest.raises(ProtectedUnitError):
        prep.recompose(doc, rows, restored[:1])
    for count in (True, 0, 2048, prep.token_capacity(len(prep._native_prompt(root)))+1):
        data = json.loads(rows[0][1])
        data["partition_v1"][1] = [count]
        raw = json.dumps(data).encode()
        with pytest.raises(ProtectedUnitError):
            prep.prepare_document_requests(doc, ((rows[0][0], raw, prep.sha(raw)), rows[1]), vocab)


def test_byte_guard_recursive_partition_and_exact_coverage(document_measurements):
    doc, _, _, vocab = document_measurements
    doc = _overflow_document(doc, " abcd. " + "Another complete statement. "*1100 + "Finally ")
    seen = []
    rows = prep.measure_document(doc, vocab, lambda p: seen.append(p) or _ids(128), lambda *_: None)
    assert len(rows) >= 4 and len(rows) == len(seen)
    assert all(len(p) <= 8192 for p in seen)
    leaves = prep.measured_objectives(doc, rows)
    assert len(prep.prepare_document_requests(doc, rows, vocab)) == len(leaves)
    assert "".join(p.raw for o in leaves for p in o.unit.pieces) == "".join(
        p.raw for p in doc.require_complete_units()[0].pieces)


@pytest.mark.parametrize("middle", [" e.g. Another ", " in Fig. 3 ", " in (London. Then) ", " 3.14 ", " et al. See "])
def test_no_unsafe_partition(document_measurements, middle):
    doc, _, _, vocab = document_measurements
    with pytest.raises(ProtectedUnitError, match="without safe"):
        prep.measure_document(_overflow_document(doc, middle), vocab, lambda _: _ids(2049),
                              lambda *_: pytest.fail("no admitted fragment"))


def test_overflow_does_not_hide_reserved_token(document_measurements):
    doc, _, _, vocab = document_measurements
    ids = _ids(2049)
    ids[12] = 248319
    with pytest.raises(ProtectedUnitError, match="reserved token"):
        prep.measure_document(_overflow_document(doc, " is sufficient. Then take "), vocab,
                              lambda _: ids, lambda *_: pytest.fail("no admitted fragment"))


def test_partition_confirm_and_recover_once(document_measurements, tmp_path, monkeypatch):
    doc, _, _, vocab = document_measurements
    doc = _overflow_document(doc, " is sufficient. Then take ")
    root, = prep.prepare_document_objectives(doc)
    rows = prep.measure_document(doc, vocab, lambda p: _ids(2049 if p == prep._native_prompt(root) else 45),
                                 lambda *_: None)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / effect.ROOT_NAME).mkdir()
    requests = prep.prepare_document_requests(doc, rows, vocab)
    mandates = tuple((raw, prep.sha(raw)) for raw in
                     (json.dumps(effect.mandate_fields(request)).encode() for request in requests))
    reservations = effect.reserve_document(doc, rows, vocab, mandates)
    outputs = ("Basta {v0}.", "Entonces tome {v0}, continúe.")
    streams = iter(effect_fixture.stream((req, raw, pin, prompt, obj), text)
                   for req, (raw, pin), (prompt, _, _), obj, text in zip(
                       requests, mandates, rows, prep.measured_objectives(doc, rows), outputs, strict=True))

    def send(port, key, body, target, check, stop):
        target.write_bytes(next(streams))

    monkeypatch.setattr(effect, "send_once", send)
    pins = effect.dispatch_document(doc, rows, vocab, reservations, 12345, "synthetic", lambda: None, lambda: None)
    confirmed = effect.confirm_document(doc, rows, vocab, reservations, pins, _synthetic_closure())
    assert len(confirmed) == 1 and len(pins) == 2
    assert confirmed == effect.recover_document(doc, rows, vocab, mandates)
    assert confirmed[0] == restore_objective(root, "Basta {v0}. Entonces tome {v1}, continúe.", root.digest)
    with pytest.raises(ProtectedUnitError, match="already entered"):
        effect.dispatch_document(doc, rows, vocab, reservations, 12345, "synthetic", lambda: None, lambda: None)


def test_partition_keeps_continuation_and_style(document_measurements):
    from core.chunking.protected_unit import combine_continued_units, split_overflow, UnitPiece
    doc, _, _, _ = document_measurements
    unit, = _overflow_document(doc, " is sufficient. Then take ").require_complete_units()
    empty = SelectedPiece("/style", 0, 0, "")
    styled = replace(unit, pieces=(UnitPiece(empty, "style_open", "", 0), unit.pieces[2],
                                  UnitPiece(empty, "style_close", "", 1)))
    with pytest.raises(ProtectedUnitError, match="without safe"):
        split_overflow(styled)
    tail = replace(unit, block_locator="/tail", pieces=(replace(
        unit.pieces[0], selection=replace(unit.pieces[0].selection, locator="/tail/content/0")),))
    left, right = split_overflow(combine_continued_units((unit, tail)))
    assert left.pieces[-1].raw.endswith(". ")
    assert right.members == (unit.block_locator, "/tail")
    assert right.joins == (len(right.pieces)-1,)
    assert right.pieces[1].occurrence == 0


@pytest.mark.parametrize("case", ["outside", "skipped", "prior", "future", "bad_mandate", "legacy"])
def test_batch_cannot_skip_or_replace_authority(configured_translation, case):
    doc, _, measurements, vocab, requests, mandates, _ = configured_translation
    first = effect.effect_digest(requests[0])
    batch = range(1)
    selected = (first,)
    if case == "outside":
        selected = (effect.effect_digest(requests[1]),)
    elif case == "skipped":
        batch = range(2)
    elif case == "prior":
        selected = (effect.effect_digest(requests[1]),)
        batch = range(1, 2)
    elif case == "future":
        effect.reserve(requests[2], *mandates[2])
    elif case == "bad_mandate":
        mandates = (*mandates[:-1], (mandates[-1][0], "0" * 64))
    else:
        batch = None
    before = _authority_snapshot()
    with pytest.raises((ProtectedUnitError, FileNotFoundError)):
        effect.reserve_document(doc, measurements, vocab, mandates, selection=selected, batch=batch)
    assert _authority_snapshot() == before


@pytest.mark.parametrize("costs,headings,ends", [
    ([(2048,), (1012,)], (), [2]),
    ([(2048,), (1013,)], (), [1, 2]),
    ([(1800,), (900, 900)], (), [1, 3]),
    ([(1700, 1700), (100,)], (), [1, 3]),
    ([(34,)] * 65, (), [64, 65]),
    ([(1400,), (1100,), (100,), (800,)], (2,), [2, 4]),
    ([(1400,), (1000,), (100,), (800,)], (2,), [3, 4]),
    ([(1400,), (1100,), (100,)], (2,), [3]),
])
def test_generation_budget_windows(costs, headings, ends):
    from apps.bootstrap import document_pipeline as pipeline
    plan = pipeline._generation_windows(tuple((cost, i in headings) for i, cost in enumerate(costs)))
    flat = [n for unit in costs for n in unit]
    assert [r.stop for r in plan] == ends
    assert [i for r in plan for i in r] == list(range(len(flat)))
    assert all(len(r) <= 64 and sum(flat[i] for i in r) <= 3060 for r in plan)


@pytest.mark.parametrize("shortage", ["ram", "commit", "disk", "none"])
def test_pause_before_reservation(tmp_path, monkeypatch, shortage):
    from types import SimpleNamespace
    from apps.lab import r5_t2_supervision as sup
    (tmp_path / "record").write_bytes(b"abc")
    monkeypatch.setattr(sup.host, "memory", lambda: (
        sup.server.RAM_INITIAL - int(shortage == "ram"), 512 * sup.host.MIB - int(shortage == "commit")))
    free = 11 * sup.host.GIB + 128 * sup.host.MIB + sup.SUMMARY_BYTES - 3 - int(shortage == "disk")
    monkeypatch.setattr(sup.shutil, "disk_usage", lambda path: SimpleNamespace(free=free))
    assert sup.generation_pause(tmp_path) == {
        "ram": "generation RAM reserve guard", "commit": "generation commit guard",
        "disk": "generation disk guard", "none": ""}[shortage]

@pytest.mark.parametrize("handle,error", [(0, 2), (0, 5), (10, 0)])
def test_restart_requires_absent_windows_job(monkeypatch, handle, error):
    from unittest.mock import Mock
    from apps.lab import r5_t2_supervision as sup

    kernel = Mock()
    kernel.OpenJobObjectW.return_value = handle
    monkeypatch.setattr(sup.host, "_dll", lambda name: kernel)
    monkeypatch.setattr(sup.ctypes, "get_last_error", lambda: error, raising=False)
    name = "Local\\R5-extraction-" + "a" * 32
    if not handle and error == 2:
        sup.require_job_gone(name)
    else:
        with pytest.raises(RuntimeError):
            sup.require_job_gone(name)
    if handle:
        kernel.CloseHandle.assert_called_once_with(handle)
    with pytest.raises(RuntimeError):
        sup.require_job_gone("invalid")


@pytest.mark.parametrize("script", ["subscript", "superscript"])
@pytest.mark.parametrize("mask", range(16))
def test_script_decorations_are_orthogonal(captured, script, mask):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.compiler.rendering.document_latex import validate_render_inputs, render_document

    evidence = _prepare_observed(captured).evidence
    first = evidence.blocks[0]
    base = first.spans[0]
    commands = (("bold", "textbf"), ("italic", "textit"), ("emphasis", "emph"), ("underline", "underline"))
    active = [pair for i, pair in enumerate(commands) if mask & (1 << i)]
    styles = (*(key for key, _ in active), script)
    a = replace(base, locator=base.locator + "/a", styles=styles, text="t&1")
    b = replace(a, locator=base.locator + "/b", styles=styles[::-1])
    first = replace(first, spans=(replace(base, text="Value "), a, b))
    doc = prepare_observed_document(replace(evidence, blocks=(first,), assets=(), editorial=()))
    assert decode_document(*encode_document(doc)) == doc
    assert (f"Revisar índice compuesto en {first.locator}" in doc.scientific_problems) == bool(mask)
    validate_render_inputs(doc, 400.)
    obj, = prep.prepare_document_objectives(doc)
    assert "Value {v0}{v1}" in obj.user_message and "t&1" not in obj.user_message
    result = restore_objective(obj, "Valor {v0}{v1}", obj.digest)
    assert [(s.kind, s.text, s.locator) for s in result.spans if s.kind != "text"] == [
        (script, "t&1", a.locator), (script, "t&1", b.locator)]
    tex = render_document(doc, (result,), (obj.digest,))
    expected = r"\text" + script + r"{t\&1}"
    for _, command in reversed(active):
        expected = "\\" + command + "{" + expected + "}"
    assert "Valor " + expected * 2 in tex
    for bad in ("Valor {v1}{v0}", "Valor {v0}", "Valor {v0}{v0}"):
        with pytest.raises(ProtectedUnitError):
            restore_objective(obj, bad, obj.digest)
