"""Development-only T2 preparation: no dispatch, authority or scientific admission."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Callable, cast

from core.chunking.document_preparation import (
    BlockAction, BlockDecision, PreparedDocument, prepare_document,
)

from core.chunking.protected_unit import SelectedPiece, identity, require
from infra.adapters.index_translate_unit import PreparedObjective, prepare_objective
from infra.adapters.index_translate_runtime import MODEL_SHA256, RUNTIME_MANIFEST_SHA256, TEMPLATE_SHA256
from core.chunking.protected_unit import prepare_unit, RestoredUnit, split_overflow
from infra.adapters.index_translate_unit import restore_objective
from infra.adapters.index_translate_vocabulary import MAX_PROMPT_BYTES, token_capacity
from infra.adapters.mineru_capture import admit_capture
from infra.adapters.mineru_middle import PROFILE
from apps.document_extraction import extract_and_prepare

VOCABULARY_SHA256 = "72251835bda7de3857a904b9b86016aba8e5d7d009698ee82d31f3b6edab39a1"
PREFIX = (248045, 846, 198)
SUFFIX = (248046, 198, 248045, 74455, 198, 248068, 271, 248069, 271)
DELIMITERS = frozenset((248044, 248045, 248046, 248068, 248069))
CONTEXT = 4096
RESERVE = 2048
REFERENCE_CONTRACT = "r5.inc5.development-reference.v1"
DOCUMENT_REFERENCE_CONTRACT = "r5.inc6.development-document-reference.v1"
DOCUMENT_REFERENCE_V2 = "r5.inc6.development-document-reference.v2"
DOCUMENT_REFERENCE_V3 = "r5.inc7.development-document-reference.v3"
TOKENIZATION_FIELDS = frozenset(("prompt_sha256", "input_tokens", "token_ids", "reserve",
                                 "context", "fits", "add_special", "parse_special"))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _constant(value: str) -> None:
    raise ValueError("invalid JSON constant: " + value)


def _read_object(data: bytes, expected: str) -> dict[str, Any]:
    require(re.fullmatch(r"[0-9a-f]{64}", expected) is not None
            and sha(data) == expected, "evidence identity mismatch")
    value = json.loads(data.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_constant)
    if not isinstance(value, dict):
        raise ValueError("expected JSON object")
    return value


def prepare_capture_objective(case_dir: Path, source: bytes, aggregate_path: Path,
                              reference_json: bytes, expected_reference_sha256: str) -> PreparedObjective:
    """Caller pins a separately reviewed development reference, not an automatic selector."""
    ref = _read_object(reference_json, expected_reference_sha256)
    require(set(ref) == {"contract", "source_sha256", "native_sha256", "receipt_sha256",
                         "aggregate_sha256", "block_locator", "selection", "reference"}
            and ref["contract"] == REFERENCE_CONTRACT
            and isinstance(ref["reference"], dict) and bool(ref["reference"]),
            "unsupported development reference")
    for field in ("source_sha256", "native_sha256", "receipt_sha256", "aggregate_sha256"):
        require(isinstance(ref[field], str) and re.fullmatch(r"[0-9a-f]{64}", ref[field]) is not None,
                "invalid reference identity")
    require(isinstance(ref["block_locator"], str) and bool(ref["block_locator"])
            and isinstance(ref["selection"], list) and bool(ref["selection"]), "invalid selection")
    selection: list[SelectedPiece] = []
    for piece in ref["selection"]:
        require(isinstance(piece, dict) and set(piece) == {"locator", "start", "end", "adjudicated"}
                and isinstance(piece["locator"], str) and isinstance(piece["adjudicated"], str)
                and type(piece["start"]) is int and type(piece["end"]) is int, "invalid selected piece")
        selection.append(SelectedPiece(**piece))
    evidence = admit_capture(case_dir, source, ref["receipt_sha256"], aggregate_path,
                             ref["aggregate_sha256"])
    unit = prepare_unit(evidence, source_sha256=ref["source_sha256"],
                        native_sha256=ref["native_sha256"], reference_sha256=expected_reference_sha256,
                        block_locator=ref["block_locator"], selection=tuple(selection))
    require(all(piece.raw == piece.selection.adjudicated for piece in unit.pieces),
            "correction outside development cut")
    return prepare_objective(unit)


def prepare_capture_document(case_dir: Path, source: bytes, aggregate_path: Path,
                             reference_json: bytes | None = None,
                             expected_reference_sha256: str | None = None, *,
                             expected_receipt_sha256: str | None = None,
                             expected_aggregate_sha256: str | None = None,
                             scientific_problems: tuple[str, ...] = ()) -> PreparedDocument:
    """Prepare one admitted capture; references are only for historical replay."""
    if reference_json is None and expected_reference_sha256 is None:
        if expected_receipt_sha256 is None or expected_aggregate_sha256 is None:
            raise ValueError("observed preparation requires both capture pins")
        # Explicit replay of already confirmed capture, not a live extractor.
        return extract_and_prepare(
            source,
            lambda data: admit_capture(case_dir, data, expected_receipt_sha256, aggregate_path,
                                       expected_aggregate_sha256),
            expected_profile=PROFILE,
            scientific_problems=scientific_problems,
        )
    if (reference_json is None or expected_reference_sha256 is None
            or expected_receipt_sha256 is not None or expected_aggregate_sha256 is not None
            or scientific_problems):
        raise ValueError("incomplete or mixed preparation inputs")
    ref = _read_object(reference_json, expected_reference_sha256)
    fields = {"contract", "source_sha256", "native_sha256", "receipt_sha256",
              "aggregate_sha256", "decisions", "problems", "reference"}
    if ref.get("contract") in (DOCUMENT_REFERENCE_V2, DOCUMENT_REFERENCE_V3):
        fields.add("scientific_problems")
    require(set(ref) == fields
            and ref["contract"] in (DOCUMENT_REFERENCE_CONTRACT, DOCUMENT_REFERENCE_V2, DOCUMENT_REFERENCE_V3)
            and isinstance(ref["reference"], dict) and bool(ref["reference"]),
            "unsupported document reference")
    scientific = ref.get("scientific_problems", [])
    require(isinstance(scientific, list)
            and all(isinstance(p, str) and bool(p.strip()) for p in scientific),
            "invalid scientific problems")
    for field in ("source_sha256", "native_sha256", "receipt_sha256", "aggregate_sha256"):
        require(isinstance(ref[field], str) and re.fullmatch(r"[0-9a-f]{64}", ref[field]) is not None,
                "invalid reference identity")
    require(isinstance(ref["decisions"], list) and bool(ref["decisions"])
            and isinstance(ref["problems"], list)
            and all(isinstance(p, str) and bool(p.strip()) for p in ref["problems"]),
            "invalid document reference decisions/problems")
    decisions: list[BlockDecision] = []
    for row in ref["decisions"]:
        require(isinstance(row, dict) and set(row) == {"locator", "action", "reason"}
                and isinstance(row["locator"], str) and bool(row["locator"])
                and isinstance(row["action"], str)
                and (row["action"] in ("translate", "preserve", "group", "unresolved")
                     or (row["action"] == "continue" and ref["contract"] == DOCUMENT_REFERENCE_V3))
                and isinstance(row["reason"], str) and bool(row["reason"].strip()),
                "invalid block decision")
        decisions.append(BlockDecision(row["locator"], cast(BlockAction, row["action"]), row["reason"]))
    evidence = admit_capture(case_dir, source, ref["receipt_sha256"], aggregate_path,
                             ref["aggregate_sha256"])
    return prepare_document(evidence, source_sha256=ref["source_sha256"], native_sha256=ref["native_sha256"],
                            reference_sha256=expected_reference_sha256, decisions=tuple(decisions),
                            problems=tuple(ref["problems"]), scientific_problems=tuple(scientific))


def prepare_document_objectives(document: PreparedDocument) -> tuple[PreparedObjective, ...]:
    """Consume all prepared units or fail; no tokenization, requests or effects."""
    return tuple(prepare_objective(unit) for unit in document.require_complete_units())


def profile_digest() -> str:
    return identity({"contract": "r5.t2.profile.v1", "model": MODEL_SHA256,
                     "runtime_manifest": RUNTIME_MANIFEST_SHA256, "template": TEMPLATE_SHA256,
                     "vocabulary": VOCABULARY_SHA256, "context": CONTEXT, "reserve": RESERVE,
                     "languages": ["en", "es"], "enable_thinking": False,
                     "add_special": True, "parse_special": True})


def admitted_vocabulary(vocabulary_json: bytes) -> tuple[int, frozenset[int]]:
    """Derive the reserved IDs from the pinned real vocabulary, not an ID threshold."""
    data = _read_object(vocabulary_json, VOCABULARY_SHA256)
    attrs, eog = data.get("attrs"), data.get("eog_ids")
    if not isinstance(attrs, list) or not isinstance(eog, list):
        raise ValueError("invalid vocabulary inventory")
    require(len(attrs) == data.get("n_vocab") == 248320
            and all(type(a) is int and 0 <= a <= 1023 for a in attrs), "invalid attributes")
    require(all(type(x) is int and 0 <= x < len(attrs) for x in eog)
            and eog == sorted(set(eog)) and {248044, 248046} <= set(eog), "invalid EOG IDs")
    reserved = frozenset(i for i, attr in enumerate(attrs) if attr == 0 or attr & (1 | 2 | 8 | 16))
    reserved = reserved | frozenset(eog) | DELIMITERS
    require(data.get("reserved_ids") == sorted(reserved), "reserved inventory mismatch")
    return len(attrs), reserved


def admit_tokenization(prompt: bytes, record: dict[str, Any],
                       vocabulary_json: bytes) -> tuple[int, ...]:
    """Structural validation only; caller establishes the native record's provenance."""
    return _admit_tokenization(prompt, record, admitted_vocabulary(vocabulary_json))


def _admit_tokenization(prompt: bytes, record: dict[str, Any],
                        vocabulary: tuple[int, frozenset[int]], *, probe: bool = False) -> tuple[int, ...]:
    n_vocab, reserved = vocabulary
    require(set(record) == TOKENIZATION_FIELDS and record["prompt_sha256"] == sha(prompt)
            and type(record["context"]) is int and record["context"] == CONTEXT
            and type(record["reserve"]) is int and record["reserve"] == RESERVE
            and (record["fits"] is True or (probe and record["fits"] is False)) and record["add_special"] is True
            and record["parse_special"] is True, "tokenization contract mismatch")
    ids = record["token_ids"]
    if not isinstance(ids, list):
        raise ValueError("invalid token IDs")
    require(type(record["input_tokens"]) is int and record["input_tokens"] == len(ids)
            and len(PREFIX) + len(SUFFIX) < len(ids) <= (token_capacity(len(prompt)) if probe else CONTEXT - RESERVE)
            and record["fits"] is (len(ids) <= CONTEXT - RESERVE)
            and all(type(x) is int and 0 <= x < n_vocab for x in ids), "IDs or budget mismatch")
    require(tuple(ids[:len(PREFIX)]) == PREFIX and tuple(ids[-len(SUFFIX):]) == SUFFIX,
            "template boundary mismatch")
    require(not set(ids[len(PREFIX):-len(SUFFIX)]) & reserved, "reserved token inside message")
    return tuple(ids)


@dataclass(frozen=True, slots=True)
class PreparedRequest:
    objective_digest: str
    profile_digest: str
    prompt_sha256: str
    tokenization_sha256: str
    body: bytes

    @property
    def request_sha256(self) -> str:
        return sha(self.body)

    @property
    def digest(self) -> str:
        return identity({"contract": "r5.t2.request-candidate.v1",
                         "objective": self.objective_digest, "profile": self.profile_digest,
                         "prompt": self.prompt_sha256, "tokenization": self.tokenization_sha256,
                         "request": self.request_sha256})


def prepare_request(objective: PreparedObjective, prompt: bytes, tokenization_json: bytes,
                    expected_tokenization_sha256: str, vocabulary_json: bytes) -> PreparedRequest:
    """Bind a caller-pinned native measurement to the new objective, not authority to send it."""
    return _prepare_request(objective, prompt, tokenization_json, expected_tokenization_sha256,
                            lambda: admitted_vocabulary(vocabulary_json))


def _native_prompt(objective: PreparedObjective) -> bytes:
    return ("<|im_start|>user\n" + objective.user_message
            + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n").encode("utf-8")


Measurements = tuple[tuple[bytes, bytes, str], ...]
MAX_DEPTH = 16
MAX_PARTS = 256


def measure_document(
    document: PreparedDocument, vocabulary_json: bytes,
    tokenize: Callable[[bytes], list[int]],
    record_measurement: Callable[[int, bytes, bytes, str], None],
) -> Measurements:
    """Only admitted leaves reach custody. Never dispatch or retry generation."""
    objectives = prepare_document_objectives(document)
    require(len({o.digest for o in objectives}) == len(objectives), "duplicate document objective")
    vocabulary = admitted_vocabulary(vocabulary_json)
    profile = profile_digest()
    measurements: list[tuple[bytes, bytes, str]] = []
    seen: set[str] = set()
    for root in objectives:
        pending = [(root, 0)]
        # Preorder overflows leading to the next leaf. Zero means the native byte guard.
        forks: list[int] = []
        leaves = 0
        while pending:
            objective, depth = pending.pop()
            prompt = _native_prompt(objective)
            ids = tokenize(prompt) if len(prompt) <= MAX_PROMPT_BYTES else []
            if not isinstance(ids, list):
                raise ValueError("invalid token IDs")
            record: dict[str, Any] = {
                "prompt_sha256": sha(prompt), "input_tokens": len(ids), "token_ids": ids,
                "reserve": RESERVE, "context": CONTEXT, "fits": len(ids) <= CONTEXT - RESERVE,
                "add_special": True, "parse_special": True, "objective_digest": objective.digest,
                "profile_digest": profile, "enable_thinking": False}
            if len(prompt) <= MAX_PROMPT_BYTES:
                _admit_tokenization(prompt, {k: record[k] for k in TOKENIZATION_FIELDS},
                                    vocabulary, probe=True)
            if len(prompt) > MAX_PROMPT_BYTES or not record["fits"]:
                require(depth < MAX_DEPTH and leaves + len(pending) + 2 <= MAX_PARTS,
                        "partition bound exceeded")
                forks.append(len(ids))
                left, right = split_overflow(objective.unit)
                pending.extend(((prepare_objective(right), depth+1), (prepare_objective(left), depth+1)))
                continue
            require(objective.digest not in seen, "duplicate document objective")
            seen.add(objective.digest)
            if depth:
                record["partition_v1"] = [root.digest, forks]
            raw = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
            pin = sha(raw)
            record_measurement(len(measurements)+1, prompt, raw, pin)
            measurements.append((prompt, raw, pin))
            forks = []
            leaves += 1
    return tuple(measurements)


def _groups(document: PreparedDocument, measurements: Measurements) -> tuple[tuple[PreparedObjective, ...], ...]:
    """Rebuild cuts from pinned overflow evidence, never accept caller-provided text or offsets."""
    roots = prepare_document_objectives(document)
    if len(measurements) == len(roots):
        return tuple((root,) for root in roots)
    require(len(roots) < len(measurements) <= MAX_PARTS*len(roots), "document measurement coverage mismatch")
    cursor = 0
    groups = []
    for root in roots:
        pending = [(root, 0)]
        leaves = []
        while pending:
            require(cursor < len(measurements) and len(leaves) < MAX_PARTS, "incomplete partition")
            _, raw, pin = measurements[cursor]
            row = _read_object(raw, pin)
            current, depth = pending.pop()
            if "partition_v1" in row:
                plan = row["partition_v1"]
                require(isinstance(plan, list) and len(plan) == 2 and plan[0] == root.digest
                        and isinstance(plan[1], list) and len(plan[1]) <= MAX_DEPTH, "partition identity mismatch")
                for count in plan[1]:
                    size = len(_native_prompt(current))
                    require(depth < MAX_DEPTH and type(count) is int and (
                        count == 0 if size > MAX_PROMPT_BYTES else CONTEXT-RESERVE < count <= token_capacity(size)),
                        "invalid partition overflow")
                    left, right = split_overflow(current.unit)
                    depth += 1
                    pending.append((prepare_objective(right), depth))
                    current = prepare_objective(left)
            require(bool(depth) == ("partition_v1" in row) and row.get("objective_digest") == current.digest,
                    "partition leaf identity mismatch")
            leaves.append(current)
            cursor += 1
        groups.append(tuple(leaves))
    require(cursor == len(measurements), "document measurement coverage mismatch")
    return tuple(groups)


def measured_objectives(document: PreparedDocument, measurements: Measurements) -> tuple[PreparedObjective, ...]:
    return tuple(o for group in _groups(document, measurements) for o in group)


def recompose(document: PreparedDocument, measurements: Measurements,
              restored: tuple[RestoredUnit, ...]) -> tuple[RestoredUnit, ...]:
    """Restore global marker order and apply full-unit checks after individual confirmation."""
    require(len(restored) == len(measurements), "incomplete confirmed partition")
    roots = prepare_document_objectives(document)
    if len(roots) == len(restored):
        return restored
    result = []
    cursor = 0
    for root, group in zip(roots, _groups(document, measurements), strict=True):
        parts = []
        occurrence = 0
        for leaf in group:
            item = restored[cursor]
            cursor += 1
            require(item.unit_digest == leaf.unit.digest and item.objective_digest == leaf.digest
                    and item.scientific_admission == "NOT_EVALUATED", "confirmed partition identity differs")
            if len(group) == 1:
                result.append(item)
                continue
            local = "".join(s.text if s.kind == "text" else "{v"+str(s.occurrence)+"}" for s in item.spans)
            require(restore_objective(leaf, local, leaf.digest) == item, "partition restitution mismatch")
            body = []
            for span in item.spans:
                if span.kind == "text":
                    body.append(span.text)
                else:
                    body.append("{v" + str(occurrence) + "}")
                    occurrence += 1
            parts.append("".join(body).strip())
        if parts:
            result.append(restore_objective(root, " ".join(parts), root.digest))
    return tuple(result)


def _prepare_request(objective: PreparedObjective, prompt: bytes, tokenization_json: bytes,
                     expected_tokenization_sha256: str,
                     vocabulary: Callable[[], tuple[int, frozenset[int]]], *, partitioned: bool = False) -> PreparedRequest:
    require(objective == prepare_objective(objective.unit), "objective content mismatch")
    record = _read_object(tokenization_json, expected_tokenization_sha256)
    if partitioned:
        require("partition_v1" in record, "missing partition record")
        record.pop("partition_v1")
    require(set(record) == TOKENIZATION_FIELDS | {"objective_digest", "profile_digest",
                                                  "enable_thinking"}
            and record["objective_digest"] == objective.digest
            and record["profile_digest"] == profile_digest()
            and record["enable_thinking"] is False, "tokenization binding mismatch")
    expected_prompt = _native_prompt(objective)
    require(len(prompt) <= MAX_PROMPT_BYTES and prompt == expected_prompt, "native prompt/ objective mismatch")
    ids = _admit_tokenization(prompt, {key: record[key] for key in TOKENIZATION_FIELDS}, vocabulary())
    # Native JSON retains IDs buffered across incomplete UTF-8 characters.
    body = {"prompt": ids, "n_predict": RESERVE, "temperature": 0.0, "seed": 42,
            "top_k": 0, "top_p": 1.0, "min_p": 0.0, "repeat_penalty": 1.0,
            "presence_penalty": 0.0, "frequency_penalty": 0.0, "dry_multiplier": 0.0,
            "ignore_eos": False, "stop": ["<|im_end|>"], "cache_prompt": False, "stream": False,
            "return_tokens": True, "n_cmpl": 1, "id_slot": 0, "n_probs": 0}
    encoded = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return PreparedRequest(objective.digest, profile_digest(), sha(prompt),
                           expected_tokenization_sha256, encoded)


def prepare_document_requests(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes,
) -> tuple[PreparedRequest, ...]:
    """Bind every objective to its caller-pinned native measurement, in document order.

    No partial result, tokenization, dispatch or scientific admission.
    """
    groups = _groups(document, measurements)
    objectives = tuple(o for group in groups for o in group)
    require(len({o.digest for o in objectives}) == len(objectives), "duplicate document objective")
    vocabulary = admitted_vocabulary(vocabulary_json)
    rows = iter(measurements)
    return tuple(_prepare_request(o, *next(rows), lambda: vocabulary, partitioned=len(group) > 1)
                 for group in groups for o in group)
