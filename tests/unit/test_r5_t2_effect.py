"""Focal custody/transport witnesses; no real model, no host closure claims."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from http.client import IncompleteRead
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from infra.adapters.r5_t2_transport import parse_response, send_once, SETTINGS
from tests.unit.test_r5_t2_preparation import candidate, captured, prepare

pytestmark = pytest.mark.unit


@pytest.fixture
def session(candidate, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / effect.ROOT_NAME).mkdir()
    request = prepare(candidate)
    mandate = json.dumps(effect.mandate_fields(request)).encode()
    return request, mandate, prep.sha(mandate), candidate[1], candidate[0]


def reserve(session):
    return effect.reserve(*session[:3])


def stream(session, text="Una base de {v0}."):
    request, _, _, prompt, _ = session
    body = json.loads(request.body)
    count = len(body["prompt"])
    events = [
        {"index": 0, "content": text, "tokens": [123], "stop": False,
         "tokens_predicted": 1, "tokens_evaluated": count},
        {"index": 0, "content": "", "tokens": [248046], "stop": False,
         "tokens_predicted": 2, "tokens_evaluated": count},
        {"index": 0, "content": "", "tokens": [], "stop": True, "id_slot": 0,
         "tokens_predicted": 2, "tokens_evaluated": count, "truncated": False,
         "stop_type": "eos", "stopping_word": "<|im_end|>",
         "generation_settings": {k: body[k] for k in SETTINGS},
         "prompt": prompt.decode(), "model": effect._model(),
         "timings": {"predicted_n": 2, "prompt_n": count, "cache_n": 0}},
    ]
    if not body["stream"]:
        return json.dumps(dict(events[-1], content=text, tokens=[123, 248046])).encode()
    return b"".join(b"data: " + json.dumps(e).encode() + b"\n\n" for e in events)


def run(session, monkeypatch, text="Una base de {v0}."):
    reservation = reserve(session)
    calls = []

    def fake(port, key, body, target, check, stop):
        assert body == session[0].body
        assert (target.parent / "STARTED.json").is_file()
        calls.append(body)
        target.write_bytes(stream(session, text))

    monkeypatch.setattr(effect, "send_once", fake)
    effect.dispatch(reservation, 12345, "synthetic", lambda: None, lambda: None)
    folder = reservation.directory
    closure = {"effect": effect.effect_digest(session[0]),
               "started_sha256": prep.sha((folder / "STARTED.json").read_bytes()),
               "transport_sha256": prep.sha((folder / "transport.json").read_bytes()),
               "worker_returncode": 0, "active_processes_at_return": 0,
               "active_processes_before_close": 0, "server_stopped": True,
               "job_closed": True, "errors": [], "http_status": 200}
    return reservation, closure, calls


def test_mandate_and_exclusive_reservation(session):
    request, mandate, pin = session[:3]
    with pytest.raises(ValueError, match="mandate pin"):
        effect.reserve(request, mandate + b" ", pin)
    bad = json.loads(mandate)
    bad["max_attempts"] = 2
    raw = json.dumps(bad).encode()
    with pytest.raises(ValueError, match="mandate binding"):
        effect.reserve(request, raw, prep.sha(raw))
    reserve(session)
    with pytest.raises(FileExistsError):
        reserve(session)
    alternate = mandate + b" "
    with pytest.raises(FileExistsError):
        effect.reserve(request, alternate, prep.sha(alternate))


def test_concurrent_reservation(session):
    def try_once(_):
        try:
            reserve(session)
            return True
        except FileExistsError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(try_once, range(2))) == [False, True]


def test_partial_reservation_blocks(session):
    folder = effect._location(session[0])
    folder.mkdir(parents=True)
    with pytest.raises(FileExistsError):
        reserve(session)


def test_send_failure_never_replays(session, monkeypatch):
    reservation = reserve(session)
    calls = []

    def failed(*args):
        calls.append(args[2])
        raise RuntimeError("lost response")

    monkeypatch.setattr(effect, "send_once", failed)
    with pytest.raises(RuntimeError, match="lost response"):
        effect.dispatch(reservation, 12345, "fake", lambda: None, lambda: None)
    with pytest.raises(FileExistsError):
        effect.dispatch(reservation, 12345, "fake", lambda: None, lambda: None)
    assert len(calls) == 1
    assert not (reservation.directory / "receipt.json").exists()


def test_confirm_and_recover_without_replay(session, monkeypatch):
    reservation, closure, calls = run(session, monkeypatch)
    effect.confirm(*session[:4], closure)
    restored = effect.recover(*session)
    assert restored == effect.recover(*session)
    assert any(s.kind == "math" for s in restored.spans)
    assert len(calls) == 1
    with pytest.raises(FileExistsError):
        effect.confirm(*session[:4], closure)
    with pytest.raises(FileExistsError):
        reserve(session)
    (reservation.directory / "transport.json").write_bytes(b"changed")
    with pytest.raises(ValueError):
        effect.recover(*session)


def test_marker_loss_is_confirmed_not_replayed(session, monkeypatch):
    reservation, closure, calls = run(session, monkeypatch, "Sin marcador.")
    effect.confirm(*session[:4], closure)
    with pytest.raises(ValueError):
        effect.recover(*session)
    assert json.loads((reservation.directory / "receipt.json").read_bytes())["state"] == "RESPONSE_CONFIRMED"
    assert len(calls) == 1


@pytest.mark.parametrize("field,value", [
    ("active_processes_at_return", 1), ("active_processes_before_close", 1),
    ("job_closed", False), ("worker_returncode", 1), ("server_stopped", False),
    ("transport_sha256", "0" * 64), ("started_sha256", "0" * 64),
])
def test_incomplete_closure(session, monkeypatch, field, value):
    reservation, closure, _ = run(session, monkeypatch)
    closure[field] = value
    with pytest.raises(ValueError, match="closure"):
        effect.confirm(*session[:4], closure)
    assert not (reservation.directory / "receipt.json").exists()


@pytest.mark.parametrize("change", [
    lambda raw: raw.replace(b'"tokens_predicted": 1', b'"tokens_predicted": 2'),
    lambda raw: raw.replace(b'"truncated": false', b'"truncated": true'),
    lambda raw: raw.replace(b'"cache_n": 0', b'"cache_n": 1'),
    lambda raw: raw.replace(b'"stop_type": "eos"', b'"stop_type": "limit"'),
    lambda raw: raw + b'data: {}\n',
    lambda raw: raw.rstrip(),
])
def test_sse_rejection(session, change):
    session = (effect._legacy_request(session[0]), *session[1:])
    with pytest.raises(ValueError):
        parse_response(change(stream(session)), session[0].body, session[3], effect._model())


def test_real_loopback_exact_bytes(session, tmp_path):
    """Real HTTP framing, synthetic response, no inference or external network."""
    body = session[0].body
    raw = stream(session)
    received = []
    checks = []
    stops = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            data = self.rfile.read(int(self.headers["Content-Length"]))
            received.append((self.path, self.headers["Content-Type"],
                             self.headers["Authorization"], data))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            target = tmp_path / "received.json"
            send_once(server.server_address[1], "synthetic", body, target,
                      lambda: checks.append(True), lambda: stops.append(True))
            assert received == [("/completion", "application/json", "Bearer synthetic", body)]
            assert target.read_bytes() == raw
            assert checks and not stops
        finally:
            server.shutdown()
            worker.join(timeout=5)
        assert not worker.is_alive()


@pytest.mark.parametrize("premature", [248044, 248046, 248063, 248064, 248065])
def test_premature_eog(session, premature):
    session = (effect._legacy_request(session[0]), *session[1:])
    first, end, terminal = [json.loads(line[6:]) for line in stream(session).splitlines() if line]
    early = dict(end, tokens=[premature], tokens_predicted=2)
    following = dict(first, tokens=[456], content=" Sigue.", tokens_predicted=3)
    end["tokens_predicted"] = 4
    terminal["tokens_predicted"] = 4
    terminal["timings"]["predicted_n"] = 4
    raw = b"".join(b"data: " + json.dumps(e).encode() + b"\n\n"
                   for e in (first, early, following, end, terminal))
    with pytest.raises(ValueError, match="premature EOG token"):
        parse_response(raw, session[0].body, session[3], effect._model())


@pytest.mark.parametrize("framing", ["length", "chunked"])
def test_incomplete_http_framing(session, tmp_path, framing):
    """A complete JSON object does not establish HTTP body completion."""
    body, raw = session[0].body, stream(session)
    assert parse_response(raw, body, session[3], effect._model()) == "Una base de {v0}."
    received = []
    stops = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self):
            received.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Connection", "close")
            if framing == "length":
                self.send_header("Content-Length", str(len(raw) + 1))
                wire = raw
            else:
                self.send_header("Transfer-Encoding", "chunked")
                wire = f"{len(raw):x}\r\n".encode() + raw + b"\r\n"
            self.end_headers()
            self.wfile.write(wire)
            self.close_connection = True

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            target = tmp_path / "incomplete.json"
            with pytest.raises(RuntimeError, match="completion transport failed") as error:
                send_once(server.server_address[1], "synthetic", body, target,
                          lambda: None, lambda: stops.append(True))
            cause = error.value.__cause__
            if framing == "length":
                assert isinstance(cause, ValueError) and "incomplete HTTP body" in str(cause)
            else:
                assert isinstance(cause, IncompleteRead)
            assert received == [body] and stops == [True]
            assert target.read_bytes() == raw
        finally:
            server.shutdown()
            worker.join(timeout=5)
        assert not worker.is_alive()


def ram_proof(reservation, **changes):
    fields = {"state": "NOT_STARTED", "phase": "PRE_JOB", "cause": "RAM guard",
              "job_created": False, "worker_launch_attempted": False,
              "available_ram": 15_715_794_944, "required_ram": 16_362_728_896,
              **effect._binding(reservation.request, reservation.mandate)}
    fields.update(changes)
    return effect._json(fields)


def closed(session):
    first = reserve(session)
    proof = ram_proof(first)
    effect.close_not_started(first, proof, prep.sha(proof))
    mandate = effect._json(effect.retake_mandate_fields(first.request, prep.sha(proof)))
    return first, proof, mandate


def test_retake_confirm_recover_preserves_first_attempt(session, monkeypatch):
    first, proof, mandate = closed(session)
    before = {p.name: p.read_bytes() for p in first.directory.iterdir()}
    resumed = effect.retake(first.request, mandate, prep.sha(mandate), 16_362_728_896)
    assert resumed.directory == first.directory / "retake"
    calls = []

    def fake(port, key, body, target, check, stop):
        calls.append(body)
        target.write_bytes(stream(session))

    monkeypatch.setattr(effect, "send_once", fake)
    effect.dispatch(resumed, 12345, "synthetic", lambda: None, lambda: None)
    folder = resumed.directory
    closure = {"effect": effect.effect_digest(first.request),
               "started_sha256": prep.sha((folder / "STARTED.json").read_bytes()),
               "transport_sha256": prep.sha((folder / "transport.json").read_bytes()),
               "worker_returncode": 0, "active_processes_at_return": 0,
               "active_processes_before_close": 0, "server_stopped": True,
               "job_closed": True, "errors": [], "http_status": 200}
    effect.confirm(first.request, mandate, prep.sha(mandate), session[3], closure)
    assert any(s.kind == "math" for s in effect.recover(
        first.request, mandate, prep.sha(mandate), session[3], session[4]).spans)
    assert before == {p.name: p.read_bytes() for p in first.directory.iterdir() if p.is_file()}
    assert (first.directory / "ENTRY.json").read_bytes() == proof
    with pytest.raises(FileExistsError):
        effect.retake(first.request, mandate, prep.sha(mandate), 17_000_000_000)
    with pytest.raises(FileExistsError):
        effect.dispatch(resumed, 12345, "synthetic", lambda: None, lambda: None)
    with pytest.raises(FileExistsError):
        effect.dispatch(first, 12345, "synthetic", lambda: None, lambda: None)
    assert calls == [first.request.body]


@pytest.mark.parametrize("change", [
    {"cause": "unknown"}, {"job_created": True}, {"worker_launch_attempted": True},
    {"job_created": 0}, {"available_ram": True}, {"available_ram": 17_000_000_000},
    {"candidate": "0" * 64}, {"phase": "POST_JOB"},
])
def test_invalid_not_started_proof(session, change):
    first = reserve(session)
    raw = ram_proof(first, **change)
    with pytest.raises(ValueError, match="pre-Job"):
        effect.close_not_started(first, raw, prep.sha(raw))
    assert not (first.directory / "ENTRY.json").exists()


def test_retake_requires_pins_and_remediation(session):
    first = reserve(session)
    proof = ram_proof(first)
    with pytest.raises(ValueError, match="closure pin"):
        effect.close_not_started(first, proof, "0" * 64)
    effect.close_not_started(first, proof, prep.sha(proof))
    mandate = effect._json(effect.retake_mandate_fields(first.request, prep.sha(proof)))
    with pytest.raises(ValueError, match="mandate pin"):
        effect.retake(first.request, mandate, "0" * 64, 17_000_000_000)
    with pytest.raises(ValueError, match="RAM guard"):
        effect.retake(first.request, mandate, prep.sha(mandate), 15_715_794_944)
    assert not (first.directory / "retake").exists()


@pytest.mark.parametrize("state", ["absent", "partial", "entered", "legacy", "contradictory"])
def test_no_retake_without_complete_positive_closure(session, state):
    first = reserve(session)
    proof = ram_proof(first)
    entry = first.directory / "ENTRY.json"
    if state == "partial":
        entry.write_bytes(b"{")
    elif state == "entered":
        entry.write_bytes(effect._entered(first.request, first.mandate))
    elif state == "legacy":
        (first.directory / "attempt.json").unlink()
        entry.write_bytes(proof)
    elif state == "contradictory":
        effect.close_not_started(first, proof, prep.sha(proof))
        (first.directory / "STARTED.json").write_bytes(b"contradiction")
    mandate = effect._json(effect.retake_mandate_fields(first.request, prep.sha(proof)))
    with pytest.raises((ValueError, FileNotFoundError)):
        effect.retake(first.request, mandate, prep.sha(mandate), 17_000_000_000)
    assert not (first.directory / "retake").exists()


def test_entry_and_not_started_are_mutually_exclusive(session, monkeypatch):
    first = reserve(session)
    proof = ram_proof(first)
    calls = []
    monkeypatch.setattr(effect, "send_once", lambda *args: calls.append(args[2]))

    def enter():
        try:
            effect.dispatch(first, 12345, "synthetic", lambda: None, lambda: None)
            return "entered"
        except (FileExistsError, ValueError):
            return "blocked"

    def close():
        try:
            effect.close_not_started(first, proof, prep.sha(proof))
            return "closed"
        except (FileExistsError, ValueError):
            return "blocked"

    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = (pool.submit(enter), pool.submit(close))
        outcomes = {future.result() for future in pending}
    assert outcomes in ({"entered", "blocked"}, {"closed", "blocked"})
    assert len(calls) == int("entered" in outcomes)


def test_concurrent_retake_and_no_second_retake(session):
    first, _, mandate = closed(session)

    def attempt(_):
        try:
            return effect.retake(first.request, mandate, prep.sha(mandate), 17_000_000_000)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        winners = [r for r in pool.map(attempt, range(2)) if r is not None]
    assert len(winners) == 1
    second = winners[0]
    proof = ram_proof(second)
    effect.close_not_started(second, proof, prep.sha(proof))
    next_mandate = effect._json(effect.retake_mandate_fields(first.request, prep.sha(proof)))
    with pytest.raises(ValueError, match="closure pin"):
        effect.retake(first.request, next_mandate, prep.sha(next_mandate), 17_000_000_000)


def test_legacy_confirmed_recovery_remains_readable(session, monkeypatch):
    reservation, closure, _ = run(session, monkeypatch)
    effect.confirm(*session[:4], closure)
    # Simulate the exact older file layout in this temporary test only.
    (reservation.directory / "ENTRY.json").unlink()
    (reservation.directory / "attempt.json").unlink()
    assert any(s.kind == "math" for s in effect.recover(*session).spans)


def test_native_json_buffered_unicode(session):
    body, prompt = session[0].body, session[3]
    text = "Tabla {v0}. †: α, β, 🙂"
    event = json.loads(stream(session, text))
    event.update(tokens=[123, 618, 254, 25, 248046], tokens_predicted=5)
    event["timings"]["predicted_n"] = 5
    raw = json.dumps(event, ensure_ascii=False).encode()
    assert parse_response(raw, body, prompt, effect._model()) == text
    event["tokens"].pop(1)
    with pytest.raises(ValueError, match="terminal counters"):
        parse_response(json.dumps(event).encode(), body, prompt, effect._model())


@pytest.mark.parametrize("patch", [
    {"tokens": [True, 248046]}, {"tokens": [-1, 248046]}, {"tokens": [248320, 248046]},
    {"tokens": [248044, 248046]}, {"tokens": [123, 456]}, {"tokens": None},
    {"tokens_predicted": 3}, {"tokens_evaluated": 0}, {"truncated": True},
    {"stop_type": "limit"}, {"stop": False}, {"stopping_word": ""}, {"index": False},
    {"id_slot": False}, {"content": None}, {"content": "\ud800"}, {"content": "�"},
    {"error": {}}, {"model": "another"}, {"prompt": "other"},
])
def test_native_json_rejects_invalid_terminal(session, patch):
    event = dict(json.loads(stream(session)), **patch)
    with pytest.raises(ValueError):
        parse_response(json.dumps(event).encode(), session[0].body, session[3], effect._model())


def test_no_format_fallback_or_ambiguous_json(session):
    raw = stream(session)
    legacy = (effect._legacy_request(session[0]), *session[1:])
    for bad in (raw[:-1], raw + raw, b'{"index":0,' + raw[1:], b'{"x":NaN,' + raw[1:],
                raw.replace(b'"stream": false', b'"stream": true'),
                raw.replace(b'"cache_n": 0', b'"cache_n": false'), stream(legacy)):
        with pytest.raises(ValueError):
            parse_response(bad, session[0].body, session[3], effect._model())
    with pytest.raises(ValueError):
        parse_response(raw, legacy[0].body, session[3], effect._model())


def test_historical_sse_recovery_and_replay_guard(session):
    current, _, _, prompt, objective = session
    old = effect._legacy_request(current)
    assert old.body == current.body.replace(b'"stream": false', b'"stream": true')
    mandate = effect._json(effect.mandate_fields(old))
    legacy = old, mandate, prep.sha(mandate), prompt, objective
    folder = effect._location(old)
    folder.mkdir(parents=True)
    assert effect._authority_request(current) == old
    with pytest.raises(ValueError, match="read-only"):
        reserve(session)
    assert not effect._location(current).exists()
    started = effect._json({"state": "STARTED", **effect._binding(old, mandate)})
    raw = stream(legacy)
    for name, data in (("request.json", old.body), ("mandate.json", mandate),
                       ("attempt.json", effect._json(effect._attempt(old, mandate))),
                       ("ENTRY.json", effect._entered(old, mandate)),
                       ("STARTED.json", started), ("transport.sse", raw)):
        (folder / name).write_bytes(data)
    closure = {"effect": effect.effect_digest(old), "started_sha256": prep.sha(started),
               "transport_sha256": prep.sha(raw), "worker_returncode": 0,
               "active_processes_at_return": 0, "active_processes_before_close": 0,
               "server_stopped": True, "job_closed": True, "errors": [], "http_status": 200}
    effect.confirm(*legacy[:4], closure)
    assert any(s.kind == "math" for s in effect.recover(*legacy).spans)
    (folder / "transport.json").write_bytes(stream(session))
    with pytest.raises(ValueError, match="unexpected transport"):
        effect.recover(*legacy)
    effect._location(current).mkdir()
    with pytest.raises(ValueError, match="conflicting"):
        effect._authority_request(current)
