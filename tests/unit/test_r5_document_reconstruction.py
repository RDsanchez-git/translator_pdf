"""Application composition boundary: real custody checks, synthetic responses."""
import json
from pathlib import Path

import pytest

from apps.document_reconstruction import recover_composition
from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import BlockDecision, prepare_document
from core.extraction.document_evidence import (
    DerivedAsset, EvidenceBlob, ExtractionEvidence, ObservedBlock, ObservedPage, ObservedSpan,
)
from tests.unit.test_r5_t2_effect import run

pytestmark = pytest.mark.unit


def blob(data):
    return EvidenceBlob(prep.sha(data), data)


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


@pytest.fixture
def confirmed_document(tmp_path, monkeypatch, request):
    reply = getattr(request, "param", "Una base de {v0}.")
    pieces = (("text", "A basis of "), ("math", "R^2"), ("text", " remains independent."))
    if isinstance(reply, tuple):
        source, reply = reply
        pieces = (("text", source),)
    # Synthetic complete document, not a selected-unit capture or physical evidence.
    locator = "/pages/0/blocks/0"
    spans = tuple(ObservedSpan(f"{locator}/content/{i}", kind, text, (), None)
                  for i, (kind, text) in enumerate(pieces))
    block = ObservedBlock(locator, None, 1, 0, "text", "text", None, None, False,
                          spans, None, None, None)
    visual = ObservedBlock("/pages/0/blocks/1", None, 1, 1, "equation", "equation",
                           None, None, None, (), "", "image.jpg", None)
    asset = DerivedAsset("image.jpg", blob(b"\xff\xd8\xfftest\xff\xd9"))
    evidence = ExtractionEvidence("test", blob(b"source"), blob(b"receipt"),
                                  blob(b"native"), blob(b"materialized"),
                                  (ObservedPage(1, 600, 800),), (block, visual), (asset,))
    document = prepare_document(
        evidence, source_sha256=evidence.source.sha256,
        native_sha256=evidence.native.sha256, reference_sha256=prep.sha(b"test reference"),
        decisions=(BlockDecision(block.locator, "translate", "test"),
                   BlockDecision(visual.locator, "preserve", "test")),
        problems=(), scientific_problems=("synthetic source finding",),
    )
    (objective,) = prep.prepare_document_objectives(document)
    attrs = [4] * 248320
    attrs[248044:] = [2] * 276
    vocab = encode({"attrs": attrs, "eog_ids": [248044, 248046, 248063, 248064, 248065],
                    "n_vocab": len(attrs), "reserved_ids": list(range(248044, 248320))})
    monkeypatch.setattr(prep, "VOCABULARY_SHA256", prep.sha(vocab))
    prompt = ("<|im_start|>user\n" + objective.user_message
              + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n").encode()
    ids = [*prep.PREFIX, 123, 456, *prep.SUFFIX]
    raw = encode({"prompt_sha256": prep.sha(prompt), "input_tokens": len(ids), "token_ids": ids,
                  "reserve": 2048, "context": 4096, "fits": True, "add_special": True,
                  "parse_special": True, "enable_thinking": False,
                  "objective_digest": objective.digest, "profile_digest": prep.profile_digest()})
    measurements = ((prompt, raw, prep.sha(raw)),)
    (request,) = prep.prepare_document_requests(document, measurements, vocab)
    mandate = encode(effect.mandate_fields(request))
    pin = prep.sha(mandate)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / effect.ROOT_NAME).mkdir()
    session = (request, mandate, pin, prompt, objective)
    reservation, closure, calls = run(session, monkeypatch, reply)
    effect.confirm(*session[:4], closure)

    def forbidden(*args):
        pytest.fail("recovery must not dispatch another effect")

    monkeypatch.setattr(effect, "send_once", forbidden)
    args = (document, measurements, vocab, ((mandate, pin),))
    return args, reservation.directory, calls


def snapshot(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def test_common_reconstruction_is_read_only(confirmed_document):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    first = recover_composition(*args)
    assert first == recover_composition(*args)
    assert first.scientific_problems == ("synthetic source finding",)
    assert b"Una base de " in first.tex
    assert rb"\(R^2\)" in first.tex
    asset = args[0].evidence.assets[0].evidence
    assert first.assets == (("assets/" + asset.sha256 + ".jpg", asset.data),)
    assert first.assets[0][0].encode() in first.tex
    assert snapshot(folder) == before and len(calls) == 1


def test_editorial_change_preserves_confirmed_identity(confirmed_document):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    a = recover_composition(*args)
    b = recover_composition(*args, paper="letter", font_size=12)
    assert a.confirmed_input_digest == b.confirmed_input_digest
    assert a.composition_digest != b.composition_digest
    assert b"12pt,letterpaper" in b.tex
    assert snapshot(folder) == before and len(calls) == 1


@pytest.mark.parametrize("name", ["receipt.json", "transport.json", "STARTED.json", "request.json"])
@pytest.mark.parametrize("missing", [True, False])
def test_missing_or_changed_confirmation_rejected(confirmed_document, name, missing):
    args, folder, calls = confirmed_document
    path = folder / name
    original = path.read_bytes()
    if missing:
        path.unlink()
    else:
        path.write_bytes(b"{}")
    before = snapshot(folder)
    with pytest.raises((ValueError, FileNotFoundError, KeyError)):
        recover_composition(*args)
    assert snapshot(folder) == before and len(calls) == 1
    path.write_bytes(original)
    assert recover_composition(*args).tex


def test_mandate_coverage_and_pin(confirmed_document):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    with pytest.raises(ValueError, match="mandate coverage"):
        recover_composition(*args[:3], ())
    mandate, _ = args[3][0]
    with pytest.raises(ValueError, match="mandate pin"):
        recover_composition(*args[:3], ((mandate, "0" * 64),))
    assert snapshot(folder) == before and len(calls) == 1


def test_render_failure_can_be_recovered_without_effect(confirmed_document):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    with pytest.raises(ValueError, match="unsupported paper"):
        recover_composition(*args, paper="unknown")
    assert snapshot(folder) == before
    assert recover_composition(*args).tex
    assert len(calls) == 1 and snapshot(folder) == before


def test_composition_uses_common_document_recovery(confirmed_document, monkeypatch):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    expected = recover_composition(*args)
    recover = effect.recover_document
    invocations = []

    def observe(*received):
        invocations.append(received)
        return recover(*received)

    def forbidden(*args, **kwargs):
        pytest.fail("composition recovery must not mutate effect authority")

    monkeypatch.setattr(effect, "recover_document", observe)
    for name in ("reserve", "reserve_document", "dispatch", "dispatch_document",
                 "confirm", "confirm_document", "_write", "send_once"):
        monkeypatch.setattr(effect, name, forbidden)

    assert recover_composition(*args) == expected
    assert invocations == [args]
    assert snapshot(folder) == before and len(calls) == 1


@pytest.mark.parametrize("confirmed_document", ["Una base de {v0} tiene 125 elementos."], indirect=True)
def test_numeric_review_recomputed_without_changing_authority(confirmed_document, monkeypatch):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    first = recover_composition(*args)
    assert first.scientific_problems == ("synthetic source finding", "[R5-NUM-COUNT] /pages/0/blocks/0")
    assert first == recover_composition(*args)
    monkeypatch.setattr("apps.document_reconstruction.numeric_warnings", lambda *_: ())
    previous = recover_composition(*args)
    assert previous.scientific_problems == args[0].scientific_problems
    assert first.confirmed_input_digest == previous.confirmed_input_digest
    assert first.composition_digest == previous.composition_digest
    assert first.tex == previous.tex and first.assets == previous.assets
    assert snapshot(folder) == before and len(calls) == 1


@pytest.mark.parametrize("confirmed_document", ["Una base de {v0}. Hay 125 elementos. Hay 125 elementos."],
                         indirect=True)
def test_prose_and_numeric_review_coexist_without_replay(confirmed_document, monkeypatch):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    first = recover_composition(*args)
    assert first.scientific_problems == (
        "synthetic source finding", "[R5-NUM-COUNT] /pages/0/blocks/0", "[R5-PROSE-REPEAT] /pages/0/blocks/0")
    assert first == recover_composition(*args)
    monkeypatch.setattr("apps.document_reconstruction.prose_warnings", lambda *_: ())
    previous = recover_composition(*args)
    assert previous.scientific_problems == first.scientific_problems[:-1]
    assert first.confirmed_input_digest == previous.confirmed_input_digest
    assert first.composition_digest == previous.composition_digest
    assert first.tex == previous.tex and first.assets == previous.assets
    assert snapshot(folder) == before and len(calls) == 1


@pytest.mark.parametrize("confirmed_document", [
    ("The effect was not statistically significant.", "El efecto fue estadísticamente significativo.")
], indirect=True)
def test_polarity_review_is_read_only_and_reproducible(confirmed_document, monkeypatch):
    args, folder, calls = confirmed_document
    before = snapshot(folder)
    first = recover_composition(*args)
    assert first.scientific_problems == (
        "synthetic source finding", "[R5-POLARITY-NEGATION] /pages/0/blocks/0")
    assert first == recover_composition(*args)
    monkeypatch.setattr("apps.document_reconstruction.polarity_warnings", lambda *_: ())
    previous = recover_composition(*args)
    assert previous.scientific_problems == first.scientific_problems[:-1]
    assert first.confirmed_input_digest == previous.confirmed_input_digest
    assert first.composition_digest == previous.composition_digest
    assert first.tex == previous.tex and first.assets == previous.assets
    assert snapshot(folder) == before and len(calls) == 1
