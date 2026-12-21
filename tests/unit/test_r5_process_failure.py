"""Abrupt Python process exits at custody boundaries; no native tools or network."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[2]
EXIT = 73
SYNTHETIC_EFFECT = b"synthetic effect, not a confirmed response"


def _subject():
    # Only custody is under test; no tokenization or native request admission.
    request = prep.PreparedRequest("a" * 64, prep.profile_digest(), "b" * 64,
                                   "c" * 64, b'{"synthetic":true,"stream":false,"return_tokens":true}')
    mandate = effect._json(effect.mandate_fields(request))
    return request, mandate, prep.sha(mandate)


def _child(home, phase):
    Path.home = classmethod(lambda cls: Path(home))
    request, mandate, pin = _subject()
    write = effect._write

    def crash_after_mandate(path, data):
        write(path, data)
        if path.name == "mandate.json":
            os._exit(EXIT)

    def synthetic_send(port, key, body, target, check, stop):
        assert body == request.body and phase == "effect"
        assert (target.parent / "ENTRY.json").read_bytes() == effect._entered(request, mandate)
        assert (target.parent / "STARTED.json").is_file()
        write(target, SYNTHETIC_EFFECT)
        os._exit(EXIT)

    effect.send_once = synthetic_send
    if phase == "reservation":
        effect._write = crash_after_mandate
    reservation = effect.reserve(request, mandate, pin)
    assert phase == "effect"
    effect.dispatch(reservation, 1, "synthetic", lambda: None, lambda: None)
    raise AssertionError("child unexpectedly returned from interruption point")


def _snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes()
            for p in folder.rglob("*") if p.is_file()}


@pytest.mark.parametrize("phase", ["reservation", "effect"])
def test_abrupt_exit_preserves_custody_and_blocks_repeat(tmp_path, monkeypatch, phase):
    home = tmp_path.resolve()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    (home / effect.ROOT_NAME).mkdir()
    request, mandate, pin = _subject()
    folder = effect._location(request)
    child = subprocess.run(
        [sys.executable, "-c",
         "import runpy,sys; runpy.run_path(sys.argv[1])['_child'](sys.argv[2],sys.argv[3])",
         str(Path(__file__).resolve()), str(home), phase],
        cwd=ROOT, capture_output=True, timeout=30, check=False,
    )
    assert child.returncode == EXIT, (child.stdout, child.stderr)
    before = _snapshot(folder)
    expected = {"mandate.json": mandate}
    if phase == "effect":
        expected.update({"request.json": request.body,
                         "attempt.json": effect._json(effect._attempt(request, mandate)),
                         "ENTRY.json": effect._entered(request, mandate),
                         "STARTED.json": effect._json({"state": "STARTED", **effect._binding(request, mandate)}),
                         "transport.json": SYNTHETIC_EFFECT})
    assert before == expected

    def forbidden(*args, **kwargs):
        pytest.fail("an interrupted effect must not be sent again")

    monkeypatch.setattr(effect, "send_once", forbidden)
    with pytest.raises(FileExistsError):
        effect.reserve(request, mandate, pin)
    with pytest.raises(FileNotFoundError if phase == "reservation" else FileExistsError):
        effect.dispatch(effect.ReservedEffect(request, mandate, folder), 1, "synthetic",
                        lambda: None, lambda: None)
    assert _snapshot(folder) == before


def _confirmation_subject(patch):
    """Two synthetic objectives; preparation, transport parsing and restoration are seams."""
    from types import SimpleNamespace

    document = object()
    prompts = (b"first synthetic prompt", b"second synthetic prompt")
    requests = tuple(prep.PreparedRequest(c * 64, prep.profile_digest(), prep.sha(prompt),
                                         "c" * 64, body)
                     for c, prompt, body in zip("ab", prompts, (b'{"id":1,"stream":false,"return_tokens":true}',
                                                           b'{"id":2,"stream":false,"return_tokens":true}'), strict=True))
    objectives = tuple(SimpleNamespace(digest=r.objective_digest) for r in requests)
    measurements = tuple((prompt, b"synthetic measurement", "c" * 64) for prompt in prompts)
    vocabulary = b"synthetic vocabulary"
    mandates = tuple(effect._json(effect.mandate_fields(r)) for r in requests)
    reservations = tuple((effect.ReservedEffect(r, m, effect._location(r)), prep.sha(m))
                         for r, m in zip(requests, mandates, strict=True))
    responses = (b"synthetic response 1", b"synthetic response 2")
    observed = tuple(prep.sha(raw) for raw in responses)
    closure = {"worker_returncode": 0, "active_processes_at_return": 0,
               "active_processes_before_close": 0, "server_stopped": True,
               "job_closed": True, "errors": []}

    def prepare_requests(doc, measured, vocab):
        assert (doc, measured, vocab) == (document, measurements, vocabulary)
        return requests

    def prepare_objectives(doc):
        assert doc is document
        return objectives

    def parse(raw, body, prompt, model):
        i = prompts.index(prompt)
        assert (raw, body, model) == (responses[i], requests[i].body, effect._model())
        return raw.decode("utf-8")

    def restore(objective, text, digest):
        i = objectives.index(objective)
        assert (text, digest) == (responses[i].decode("utf-8"), requests[i].objective_digest)
        return text

    patch.setattr(effect, "prepare_document_requests", prepare_requests)
    patch.setattr(effect, "prepare_document_objectives", prepare_objectives)
    patch.setattr(effect, "parse_response", parse)
    patch.setattr(effect, "restore_objective", restore)
    return (document, measurements, vocabulary, reservations, observed, closure), responses


def _confirmation_child(home, phase):
    Path.home = classmethod(lambda cls: Path(home))
    with pytest.MonkeyPatch.context() as patch:
        args, responses = _confirmation_subject(patch)
        document, measurements, vocabulary, reservations, observed, _ = args
        write, publish, link = effect._write, effect._write_receipt, os.link
        first, second = (r.directory / "receipt.json" for r, _ in reservations)
        calls = []

        def send(port, key, body, target, check, stop):
            i = len(calls)
            assert body == reservations[i][0].request.body
            calls.append(body)
            write(target, responses[i])

        patch.setattr(effect, "send_once", send)
        for r, pin in reservations:
            assert effect.reserve(r.request, r.mandate, pin) == r
        assert effect.dispatch_document(document, measurements, vocabulary, reservations, 1,
                                        "synthetic", lambda: None, lambda: None) == observed
        assert len(calls) == 2

        def crash_between(path, data):
            publish(path, data)
            if path == first:
                os._exit(EXIT)

        def crash_during_staging(path, data):
            if path.name == second.name and path.parent.parent == second.parent:
                write(path, data[:17])
                os._exit(EXIT)
            write(path, data)

        def crash_after_link(source, destination):
            link(source, destination)
            if destination == second:
                os._exit(EXIT)

        if phase == "between":
            patch.setattr(effect, "_write_receipt", crash_between)
        elif phase == "staging":
            patch.setattr(effect, "_write", crash_during_staging)
        else:
            assert phase == "published"
            patch.setattr(os, "link", crash_after_link)
        effect.confirm_document(*args)
    raise AssertionError("child unexpectedly returned from confirmation interruption")


def _expected_confirmation(reservation, response, closure):
    request, mandate, folder = reservation.request, reservation.mandate, reservation.directory
    binding = effect._binding(request, mandate)
    started = effect._json({"state": "STARTED", **binding})
    per_effect = {**closure, "effect": binding["effect"], "started_sha256": prep.sha(started),
                  "transport_sha256": prep.sha(response), "http_status": 200}
    receipt = effect._json({"contract": "r5.t2.confirmed-response.v1", "state": "RESPONSE_CONFIRMED",
                            **binding, "started_sha256": prep.sha(started),
                            "transport_sha256": prep.sha(response), "closure": per_effect,
                            "response_sha256": prep.sha(response), "scientific_admission": "NOT_EVALUATED"})
    files = {"mandate.json": mandate, "request.json": request.body,
             "attempt.json": effect._json(effect._attempt(request, mandate)),
             "ENTRY.json": effect._entered(request, mandate), "STARTED.json": started,
             "transport.json": response}
    return files, receipt


@pytest.mark.parametrize("phase", ["between", "staging", "published"])
def test_abrupt_confirmation_reconciles_only_missing_receipts(tmp_path, monkeypatch, phase):
    home = tmp_path.resolve()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    (home / effect.ROOT_NAME).mkdir()
    args, responses = _confirmation_subject(monkeypatch)
    document, measurements, vocabulary, reservations, _, closure = args
    child = subprocess.run(
        [sys.executable, "-c",
         "import runpy,sys; runpy.run_path(sys.argv[1])['_confirmation_child'](sys.argv[2],sys.argv[3])",
         str(Path(__file__).resolve()), str(home), phase],
        cwd=ROOT, capture_output=True, timeout=30, check=False,
    )
    assert child.returncode == EXIT, (child.stdout, child.stderr)
    before = tuple(_snapshot(r.directory) for r, _ in reservations)
    expected = tuple(_expected_confirmation(r, raw, closure)
                     for (r, _), raw in zip(reservations, responses, strict=True))
    for i, (files, receipt) in enumerate(expected):
        if i == 0 or phase == "published":
            files["receipt.json"] = receipt
        if i == 1 and phase in ("staging", "published"):
            abandoned = set(before[i]) - set(files)
            assert len(abandoned) == 1
            name = abandoned.pop()
            relative = Path(name)
            assert len(relative.parts) == 2 and relative.parts[0].startswith(".receipt-")
            assert relative.name == "receipt.json"
            files[name] = receipt[:17] if phase == "staging" else receipt
        assert before[i] == files

    def forbidden(*args, **kwargs):
        pytest.fail("interrupted confirmation must not send or republish a receipt")

    monkeypatch.setattr(effect, "send_once", forbidden)
    for r, pin in reservations:
        with pytest.raises(FileExistsError):
            effect.reserve(r.request, r.mandate, pin)
    with pytest.raises(ValueError, match="already entered"):
        effect.dispatch_document(document, measurements, vocabulary, reservations, 1,
                                 "synthetic", lambda: None, lambda: None)
    assert tuple(_snapshot(r.directory) for r, _ in reservations) == before
    original = effect._write_receipt
    published = []

    def track(path, data):
        published.append(path)
        original(path, data)

    monkeypatch.setattr(effect, "_write_receipt", track)
    restored = effect.confirm_document(*args, allow_existing=True)
    assert restored == tuple(raw.decode("utf-8") for raw in responses)
    assert published == ([] if phase == "published" else [reservations[1][0].directory / "receipt.json"])
    after = tuple(_snapshot(r.directory) for r, _ in reservations)
    assert after == (before[0], {**before[1], "receipt.json": expected[1][1]})
    monkeypatch.setattr(effect, "_write_receipt", forbidden)
    assert effect.confirm_document(*args, allow_existing=True) == restored
    assert tuple(_snapshot(r.directory) for r, _ in reservations) == after


def _not_started_proof(first):
    return effect._json({"state": "NOT_STARTED", "phase": "PRE_JOB", "cause": "RAM guard",
                         "job_created": False, "worker_launch_attempted": False,
                         "available_ram": 1, "required_ram": 2,
                         **effect._binding(first.request, first.mandate)})


def _winner_receipt_bytes():
    # Only the publication boundary is exercised here, not receipt admission.
    return effect._json({"synthetic": "winning receipt bytes"})


def _competing_child(home, phase):
    Path.home = classmethod(lambda cls: Path(home))
    request, mandate, _ = _subject()
    first = effect.ReservedEffect(request, mandate, effect._location(request))
    if phase == "receipt":
        effect._write_receipt(first.directory / "receipt.json", _winner_receipt_bytes())
        return
    assert phase == "retake"
    proof = _not_started_proof(first)
    effect.close_not_started(first, proof, prep.sha(proof))
    second_mandate = effect._json(effect.retake_mandate_fields(request, prep.sha(proof)))
    second = effect.retake(request, second_mandate, prep.sha(second_mandate), 2)
    calls = []

    def send(port, key, body, target, check, stop):
        assert body == request.body and target == second.directory / "transport.json"
        calls.append(body)
        effect._write(target, SYNTHETIC_EFFECT)

    effect.send_once = send
    effect.dispatch(second, 1, "synthetic", lambda: None, lambda: None)
    assert calls == [request.body]


def _run_competitor(home, phase):
    child = subprocess.run(
        [sys.executable, "-c",
         "import runpy,sys; runpy.run_path(sys.argv[1])['_competing_child'](sys.argv[2],sys.argv[3])",
         str(Path(__file__).resolve()), str(home), phase],
        cwd=ROOT, capture_output=True, timeout=30, check=False,
    )
    assert child.returncode == 0, (child.stdout, child.stderr)


def test_delayed_first_attempt_cannot_enter_after_retake(tmp_path, monkeypatch):
    home = tmp_path.resolve()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    (home / effect.ROOT_NAME).mkdir()
    request, mandate, pin = _subject()
    first = effect.reserve(request, mandate, pin)
    folder = first.directory
    before = _snapshot(folder)
    assert before == {"mandate.json": mandate, "request.json": request.body,
                      "attempt.json": effect._json(effect._attempt(request, mandate))}
    proof = _not_started_proof(first)
    second_mandate = effect._json(effect.retake_mandate_fields(request, prep.sha(proof)))
    expected = {**before, "ENTRY.json": proof,
                "retake/mandate.json": second_mandate, "retake/request.json": request.body,
                "retake/attempt.json": effect._json({**effect._attempt(request, second_mandate),
                                                   "available_ram": 2}),
                "retake/ENTRY.json": effect._entered(request, second_mandate),
                "retake/STARTED.json": effect._json({"state": "STARTED",
                                                   **effect._binding(request, second_mandate)}),
                "retake/transport.json": SYNTHETIC_EFFECT}
    checks = []

    def pause_before_entry():
        assert not checks and _snapshot(folder) == before
        checks.append(True)
        _run_competitor(home, "retake")
        assert _snapshot(folder) == expected

    def forbidden(*args, **kwargs):
        pytest.fail("the stale first attempt must not send or parse a response")

    monkeypatch.setattr(effect, "send_once", forbidden)
    monkeypatch.setattr(effect, "parse_response", forbidden)
    with pytest.raises(FileExistsError) as error:
        effect.dispatch(first, 1, "synthetic", pause_before_entry, lambda: None)
    assert Path(error.value.filename) == folder / "ENTRY.json"
    assert checks == [True] and _snapshot(folder) == expected
    with pytest.raises(ValueError, match="ENTRY differs"):
        effect.confirm(request, mandate, pin, b"", {})
    assert _snapshot(folder) == expected


def test_delayed_receipt_writer_cannot_replace_winner(tmp_path, monkeypatch):
    home = tmp_path.resolve()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    (home / effect.ROOT_NAME).mkdir()
    request, mandate, pin = _subject()
    reservation = effect.reserve(request, mandate, pin)
    folder = reservation.directory
    target = folder / "receipt.json"
    abandoned = folder / ".receipt-abandoned" / "receipt.json"
    abandoned.parent.mkdir()
    effect._write(abandoned, b"prior abandoned staging")
    before = _snapshot(folder)
    before_dirs = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_dir()}
    stale = effect._json({"synthetic": "incompatible stale receipt bytes"})
    winner = _winner_receipt_bytes()
    link = os.link
    seen = []

    def pause_before_link(source, destination):
        assert destination == target and not seen
        assert source.parent.parent == folder and source.parent.name.startswith(".receipt-")
        assert source != abandoned and source.read_bytes() == stale and not target.exists()
        seen.append(source)
        _run_competitor(home, "receipt")
        assert target.read_bytes() == winner and source.read_bytes() == stale
        assert _snapshot(folder) == {**before, "receipt.json": winner,
                                     source.relative_to(folder).as_posix(): stale}
        link(source, destination)

    monkeypatch.setattr(os, "link", pause_before_link)
    with pytest.raises(FileExistsError):
        effect._write_receipt(target, stale)
    assert len(seen) == 1 and not seen[0].parent.exists()
    assert _snapshot(folder) == {**before, "receipt.json": winner}
    assert {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_dir()} == before_dirs


def _confirmed_representation(root, monkeypatch):
    from tests.unit import test_r5_mineru_middle as fixture

    original = fixture._fixture

    def with_prose():
        source, native = original()
        paragraph = native["pages"][0]["blocks"][0]
        paragraph.pop("continues_prev")
        paragraph["content"] = [{"type": "text", "content": "Given "},
                                *paragraph["content"],
                                {"type": "text", "content": ", proceed."}]
        return source, native

    monkeypatch.setattr(fixture, "_fixture", with_prose)
    return fixture._supervised_capture(root / "confirmed")


def _prepare_representation(case, source, receipt_pin, aggregate, aggregate_pin):
    return prep.prepare_capture_document(
        case, source, aggregate, expected_receipt_sha256=receipt_pin,
        expected_aggregate_sha256=aggregate_pin,
        scientific_problems=("synthetic finding retained",),
    )


def _capture_for_interruption(case, output, *, permit_parse=True):
    from infra.adapters.mineru_native import capture_native

    source = (case / "capture/source.pdf").read_bytes()
    native = (case / "capture/native_middle.json").read_bytes()
    exported = (case / "capture/official/middle_json.json").read_bytes()

    class Result:
        def to_json(self):
            return native.decode("utf-8")

        def save(self, writer):
            writer.write("middle_json.json", exported[:17])
            os._exit(EXIT)

    class Parser:
        def parse(self, path, *, page_range):
            assert permit_parse, "existing capture must be rejected before parse"
            assert path.read_bytes() == source and page_range == ""
            return Result()

        def close(self):
            pass

    def forbidden_reader(payload):
        pytest.fail("interrupted export must not reach round-trip admission")

    capture_native(parser=Parser(), reader=forbidden_reader, source=source,
                   expected_sha256=prep.sha(source), expected_pages=1, output=output)


def _representation_child(root, phase, receipt_pin, aggregate_pin):
    from apps.lab import r5_t2_snapshot as snapshot

    root = Path(root)
    case = root / "confirmed/D14"
    if phase == "capture":
        _capture_for_interruption(case, root / "interrupted/D14/capture")
    else:
        assert phase == "snapshot"
        source = (case / "capture/source.pdf").read_bytes()
        document = _prepare_representation(case, source, receipt_pin,
                                           case.parent / "aggregate.json", aggregate_pin)
        raw, _ = snapshot.encode_document(document)
        effect._write(root / "interrupted/document.json", raw[:17])
        os._exit(EXIT)
    raise AssertionError("child unexpectedly returned from representation interruption")


def _run_representation_child(root, phase, receipt_pin, aggregate_pin):
    child = subprocess.run(
        [sys.executable, "-c",
         "import runpy,sys; runpy.run_path(sys.argv[1])['_representation_child'](*sys.argv[2:])",
         str(Path(__file__).resolve()), str(root), phase, receipt_pin, aggregate_pin],
        cwd=ROOT, capture_output=True, timeout=30, check=False,
    )
    assert child.returncode == EXIT, (child.stdout, child.stderr)


def test_abrupt_native_export_is_not_admitted(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    case, source, receipt_pin, aggregate, aggregate_pin = _confirmed_representation(root, monkeypatch)
    confirmed = _snapshot(case.parent)
    document = _prepare_representation(case, source, receipt_pin, aggregate, aggregate_pin)
    interrupted = root / "interrupted/D14"
    interrupted.mkdir(parents=True)
    _run_representation_child(root, "capture", receipt_pin, aggregate_pin)
    expected = {"capture/source.pdf": source,
                "capture/native_middle.json": confirmed["D14/capture/native_middle.json"],
                "capture/official/middle_json.json": confirmed["D14/capture/official/middle_json.json"][:17]}
    assert _snapshot(interrupted) == expected
    assert not (interrupted / "capture/worker_result.json").exists()
    assert not (interrupted / "case_summary.json").exists()
    assert not (interrupted.parent / "aggregate.json").exists()
    for aggregate_path in (interrupted.parent / "aggregate.json", aggregate):
        with pytest.raises(FileNotFoundError):
            _prepare_representation(interrupted, source, receipt_pin, aggregate_path, aggregate_pin)
    # Reentry must fail before calling the parser: the capture directory already exists.
    with pytest.raises(FileExistsError):
        _capture_for_interruption(case, interrupted / "capture", permit_parse=False)
    assert _snapshot(interrupted) == expected
    assert _prepare_representation(case, source, receipt_pin, aggregate, aggregate_pin) == document
    assert _snapshot(case.parent) == confirmed


def test_abrupt_snapshot_rebuilds_from_confirmed_capture(tmp_path, monkeypatch):
    from apps.lab import r5_t2_snapshot as snapshot
    from core.chunking.protected_unit import ProtectedUnitError

    root = tmp_path.resolve()
    case, source, receipt_pin, aggregate, aggregate_pin = _confirmed_representation(root, monkeypatch)
    confirmed = _snapshot(case.parent)
    document = _prepare_representation(case, source, receipt_pin, aggregate, aggregate_pin)
    objectives = prep.prepare_document_objectives(document)
    assert objectives
    raw, pin = snapshot.encode_document(document)
    interrupted = root / "interrupted"
    interrupted.mkdir()
    _run_representation_child(root, "snapshot", receipt_pin, aggregate_pin)
    target = interrupted / "document.json"
    assert _snapshot(interrupted) == {"document.json": raw[:17]}
    with pytest.raises(ProtectedUnitError, match="snapshot pin differs"):
        snapshot.decode_document(target.read_bytes(), pin)
    with pytest.raises(FileExistsError):
        effect._write(target, raw)
    recovered = _prepare_representation(case, source, receipt_pin, aggregate, aggregate_pin)
    assert recovered == document
    assert prep.prepare_document_objectives(recovered) == objectives
    assert snapshot.encode_document(recovered) == (raw, pin)
    assert snapshot.decode_document(raw, pin) == recovered
    assert _snapshot(interrupted) == {"document.json": raw[:17]}
    assert _snapshot(case.parent) == confirmed
