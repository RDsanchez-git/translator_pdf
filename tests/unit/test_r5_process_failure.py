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
                                   "c" * 64, b'{"synthetic":true}')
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
                         "transport.sse": SYNTHETIC_EFFECT})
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
