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
               "transport_sha256": prep.sha((folder / "transport.sse").read_bytes()),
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
    (reservation.directory / "transport.sse").write_bytes(b"changed")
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
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            target = tmp_path / "received.sse"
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
    """A complete SSE terminal does not establish HTTP body completion."""
    body, raw = session[0].body, stream(session)
    assert parse_response(raw, body, session[3], effect._model()) == "Una base de {v0}."
    received = []
    stops = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self):
            received.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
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
            target = tmp_path / "incomplete.sse"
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
