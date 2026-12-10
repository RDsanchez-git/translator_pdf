"""Application composition boundary: real custody checks, synthetic responses."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from apps.document_reconstruction import recover_composition
from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import BlockDecision, prepare_document
from infra.adapters.mineru_capture import admit_capture
from tests.unit.test_r5_t2_effect import session, run, stream
from tests.unit.test_r5_t2_preparation import candidate, captured, encode

pytestmark = pytest.mark.unit


@pytest.fixture
def confirmed_document(session, candidate, captured, monkeypatch):
    case, source, aggregate, ref = captured
    evidence = admit_capture(case, source, ref["receipt_sha256"], aggregate, ref["aggregate_sha256"])
    # The capture fixture can contain other blocks; use a single admitted
    # linguistic unit here, with the same reference identity as its objective.
    block = evidence.blocks[0]
    evidence = replace(evidence, blocks=(block,), assets=())
    document = prepare_document(
        evidence, source_sha256=evidence.source.sha256,
        native_sha256=evidence.native.sha256,
        reference_sha256=prep.sha(encode(ref)),
        decisions=(BlockDecision(block.locator, "translate", "test"),),
        problems=(), scientific_problems=("synthetic source finding",),
    )
    request, mandate, pin, prompt, objective = session
    assert prep.prepare_document_objectives(document) == (objective,)
    reservation, closure, calls = run(session, monkeypatch)
    effect.confirm(*session[:4], closure)
    raw = encode(candidate[2])
    args = (document, ((prompt, raw, prep.sha(raw)),), candidate[3], ((mandate, pin),))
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
    assert first.assets == ()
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


@pytest.mark.parametrize("name", ["receipt.json", "transport.sse", "STARTED.json", "request.json"])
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
