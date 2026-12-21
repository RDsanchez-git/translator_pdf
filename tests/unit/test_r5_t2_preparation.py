"""Development-only consumer tests. Synthetic token IDs are not native evidence."""
import json

import pytest

from apps.lab import r5_t2_preparation as prep
from core.chunking.protected_unit import ProtectedUnitError
from infra.adapters.mineru_middle import EvidenceError
from tests.unit import test_r5_mineru_middle as capture_fixture

pytestmark = pytest.mark.unit


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


@pytest.fixture
def captured(tmp_path, monkeypatch):
    original = capture_fixture._fixture

    def fixture():
        pdf, doc = original()
        block = doc["pages"][0]["blocks"][0]
        block["content"] = [
            {"type": "text", "content": "A basis of "},
            {"type": "equation_inline", "content": r"R^2"},
            {"type": "text", "content": " remains independent."},
        ]
        return pdf, doc

    monkeypatch.setattr(capture_fixture, "_fixture", fixture)
    case, source, receipt, aggregate, aggregate_sha = capture_fixture._supervised_capture(tmp_path.resolve())
    native = (case / "capture/native_middle.json").read_bytes()
    locator = "/pages/0/blocks/0"
    selection = [{"locator": f"{locator}/content/{i}", "start": 0, "end": len(s), "adjudicated": s}
                 for i, s in enumerate(("A basis of ", "R^2", " remains independent."))]
    ref = {"contract": prep.REFERENCE_CONTRACT, "source_sha256": prep.sha(source),
           "native_sha256": prep.sha(native), "receipt_sha256": receipt,
           "aggregate_sha256": aggregate_sha, "block_locator": locator,
           "selection": selection, "reference": {"scope": "synthetic development witness"}}
    return case, source, aggregate, ref


def objective(captured):
    case, source, aggregate, ref = captured
    raw = encode(ref)
    return prep.prepare_capture_objective(case, source, aggregate, raw, prep.sha(raw))


def test_capture_to_objective_without_correction(captured):
    obj = objective(captured)
    assert all(p.raw == p.selection.adjudicated for p in obj.unit.pieces)
    assert "A basis of {v0} remains independent." in obj.user_message
    assert obj.unit.reference_sha256 == prep.sha(encode(captured[3]))


@pytest.mark.parametrize("field", ["source_sha256", "native_sha256", "receipt_sha256", "aggregate_sha256"])
def test_wrong_reference_binding(captured, field):
    captured[3][field] = "0" * 64
    with pytest.raises((ProtectedUnitError, EvidenceError)):
        objective(captured)


def test_reference_pin_and_duplicate_keys(captured):
    case, source, aggregate, ref = captured
    raw = encode(ref)
    with pytest.raises(ProtectedUnitError, match="evidence identity"):
        prep.prepare_capture_objective(case, source, aggregate, raw + b" ", prep.sha(raw))
    duplicate = raw[:-1] + b',"contract":"r5.inc5.development-reference.v1"}'
    with pytest.raises(ProtectedUnitError, match="duplicate"):
        prep.prepare_capture_objective(case, source, aggregate, duplicate, prep.sha(duplicate))


def test_no_correction(captured):
    captured[3]["selection"][0]["adjudicated"] = "A changed basis of "
    with pytest.raises(ProtectedUnitError, match="correction outside"):
        objective(captured)


def test_tampered_capture(captured):
    (captured[0] / "capture/source.pdf").write_bytes(b"changed")
    with pytest.raises(EvidenceError, match="artifact identity"):
        objective(captured)


def test_no_historical_mode(captured):
    case, source, aggregate, ref = captured
    raw = encode(ref)
    with pytest.raises(TypeError):
        prep.prepare_capture_objective(case, source, aggregate, raw, prep.sha(raw), historical=True)


@pytest.fixture
def candidate(captured, monkeypatch):
    obj = objective(captured)
    # Synthetic inventory deliberately pinned only within this test.
    attrs = [4] * 248320
    attrs[248044:] = [2] * 276
    eog = [248044, 248046, 248063, 248064, 248065]
    vocab = encode({"attrs": attrs, "eog_ids": eog, "n_vocab": len(attrs),
                    "reserved_ids": list(range(248044, 248320))})
    monkeypatch.setattr(prep, "VOCABULARY_SHA256", prep.sha(vocab))
    prompt = ("<|im_start|>user\n" + obj.user_message
              + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n").encode()
    ids = [*prep.PREFIX, 123, 456, *prep.SUFFIX]
    record = {"prompt_sha256": prep.sha(prompt), "input_tokens": len(ids), "token_ids": ids,
              "reserve": 2048, "context": 4096, "fits": True, "add_special": True,
              "parse_special": True, "enable_thinking": False,
              "objective_digest": obj.digest, "profile_digest": prep.profile_digest()}
    return obj, prompt, record, vocab


def prepare(candidate):
    obj, prompt, record, vocab = candidate
    raw = encode(record)
    return prep.prepare_request(obj, prompt, raw, prep.sha(raw), vocab)


def test_request_exact_bytes_and_binding(candidate):
    obj, prompt, record, _ = candidate
    request = prepare(candidate)
    body = json.loads(request.body)
    assert body == {"prompt": record["token_ids"], "n_predict": 2048, "temperature": 0.0,
                    "seed": 42, "top_k": 0, "top_p": 1.0, "min_p": 0.0,
                    "repeat_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0,
                    "dry_multiplier": 0.0, "ignore_eos": False, "stop": ["<|im_end|>"],
                    "cache_prompt": False, "stream": False, "return_tokens": True,
                    "n_cmpl": 1, "id_slot": 0, "n_probs": 0}
    assert request.request_sha256 == prep.sha(request.body)
    assert request.objective_digest == obj.digest
    assert request.prompt_sha256 == prep.sha(prompt)
    assert request.tokenization_sha256 == prep.sha(encode(record))
    assert request == prepare(candidate) and request.digest == prepare(candidate).digest


@pytest.mark.parametrize("field,value", [
    ("objective_digest", "0" * 64), ("profile_digest", "0" * 64),
    ("prompt_sha256", "0" * 64), ("context", 8192), ("reserve", 1024),
    ("fits", 1), ("add_special", False), ("parse_special", False),
    ("enable_thinking", 0), ("input_tokens", True),
])
def test_tokenization_binding_and_flags(candidate, field, value):
    candidate[2][field] = value
    with pytest.raises(ProtectedUnitError):
        prepare(candidate)


@pytest.mark.parametrize("interior", [[248045], [248319], [248320], [-1], [True], [], [1] * 2048])
def test_invalid_interior(candidate, interior):
    record = candidate[2]
    record["token_ids"] = [*prep.PREFIX, *interior, *prep.SUFFIX]
    record["input_tokens"] = len(record["token_ids"])
    with pytest.raises(ProtectedUnitError):
        prepare(candidate)


def test_changed_prompt_with_matching_record(candidate):
    obj, prompt, record, vocab = candidate
    prompt += b" "
    record["prompt_sha256"] = prep.sha(prompt)
    with pytest.raises(ProtectedUnitError, match="native prompt"):
        prepare((obj, prompt, record, vocab))


def test_tokenization_pin_and_vocabulary_pin(candidate):
    obj, prompt, record, vocab = candidate
    raw = encode(record)
    with pytest.raises(ProtectedUnitError, match="evidence identity"):
        prep.prepare_request(obj, prompt, raw + b" ", prep.sha(raw), vocab)
    with pytest.raises(ProtectedUnitError, match="evidence identity"):
        prepare((obj, prompt, record, vocab + b" "))


def test_invalid_boundary(candidate):
    candidate[2]["token_ids"][-1] = 1
    with pytest.raises(ProtectedUnitError, match="template boundary"):
        prepare(candidate)


def test_reserved_inventory_inconsistency(candidate, monkeypatch):
    obj, prompt, record, vocab = candidate
    data = json.loads(vocab)
    data["reserved_ids"].pop()
    changed = encode(data)
    monkeypatch.setattr(prep, "VOCABULARY_SHA256", prep.sha(changed))
    # A changed vocabulary also changes the profile identity. First verify
    # that the stale record is rejected, then isolate the inventory check.
    with pytest.raises(ProtectedUnitError, match="tokenization binding mismatch"):
        prepare((obj, prompt, record, changed))
    record["profile_digest"] = prep.profile_digest()
    with pytest.raises(ProtectedUnitError, match="reserved inventory"):
        prepare((obj, prompt, record, changed))
