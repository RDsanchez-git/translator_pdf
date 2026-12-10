"""Custody protocol with synthetic PDFs and simulated supervisor closures."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Event

import fitz
import pytest

from apps import document_compilation as compilation
from apps.document_reconstruction import RecoveredComposition
from core.chunking.protected_unit import identity
from apps.lab.r5_t2_preparation import sha

pytestmark = pytest.mark.unit
PIN = "b" * 64


@pytest.fixture
def subject(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / compilation.ROOT_NAME).mkdir()
    tex = b"synthetic TeX"
    asset = b"\xff\xd8\xfftest\xff\xd9"
    assets = (("assets/" + sha(asset) + ".jpg", asset),)
    confirmed = "a" * 64
    digest = identity({"contract": "r5.recovered-composition.v1", "confirmed_input": confirmed,
                       "tex": sha(tex), "assets": [(name, sha(data)) for name, data in assets]})
    return RecoveredComposition(confirmed, digest, tex, assets, ("source finding",))


def pdf_bytes(*, encrypted=False):
    with fitz.open() as doc:
        doc.new_page().insert_text((72, 72), "Synthetic technical witness")
        if encrypted:
            return doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="user")
        return doc.tobytes()


def closure(pin, *, rc=0, pdf=None):
    return {"compiler_sha256": pin, "returncode": rc, "job_closed": True,
            "active_processes_at_return": 0, "active_processes_before_close": 0,
            "assigned": True, "exact_job_member": True, "normal_zero_active_verified": True,
            "passes": 1, "pdf_sha256": sha(pdf) if pdf is not None else None,
            "pdf_bytes": len(pdf) if pdf is not None else None, "pages": 1 if pdf is not None else None}


def success(work, pin):
    pdf = pdf_bytes()
    (work / "document.pdf").write_bytes(pdf)
    return closure(pin, pdf=pdf)


def failure(work, pin):
    (work / "document.pdf").write_bytes(b"partial diagnostic output")
    return closure(pin, rc=1)


def forbidden(*args):
    pytest.fail("supervisor must not be invoked")


def authority():
    return Path.home() / compilation.ROOT_NAME / compilation.AUTHORITY_NAME


def attempt_one():
    return next(authority().iterdir()) / "1"


def test_confirm_and_recover(subject):
    first = compilation.compile_or_recover(subject, PIN, success)
    assert first.state == "COMPILED_PENDING_REVIEW" and first.attempt == 1
    assert first.pdf_sha256 == sha(first.pdf_path.read_bytes())
    assert compilation.compile_or_recover(subject, PIN, forbidden) == first
    assert compilation.compile_or_recover(subject, PIN, forbidden, retake=True) == first


def test_failed_closed_explicit_retake(subject):
    failed = compilation.compile_or_recover(subject, PIN, failure)
    assert failed.state == "FAILED_CLOSED" and failed.pdf_path is None
    assert compilation.compile_or_recover(subject, PIN, forbidden) == failed
    first = (attempt_one() / "receipt.json").read_bytes()
    second = compilation.compile_or_recover(subject, PIN, success, retake=True)
    assert second.attempt == 2 and second.state == "COMPILED_PENDING_REVIEW"
    assert compilation.compile_or_recover(subject, PIN, forbidden) == second
    assert (attempt_one() / "receipt.json").read_bytes() == first


def test_retake_limit(subject):
    compilation.compile_or_recover(subject, PIN, failure)
    second = compilation.compile_or_recover(subject, PIN, failure, retake=True)
    assert second.attempt == 2 and second.state == "FAILED_CLOSED"
    assert compilation.compile_or_recover(subject, PIN, forbidden, retake=True) == second


def test_interruption_is_uncertain(subject):
    def interrupted(work, pin):
        success(work, pin)
        raise RuntimeError("lost closure")
    with pytest.raises(RuntimeError, match="lost closure"):
        compilation.compile_or_recover(subject, PIN, interrupted)
    with pytest.raises(ValueError, match="uncertain"):
        compilation.compile_or_recover(subject, PIN, forbidden, retake=True)


@pytest.mark.parametrize("field,value", [("job_closed", False), ("assigned", False),
    ("exact_job_member", False), ("normal_zero_active_verified", False),
    ("active_processes_at_return", 1), ("active_processes_before_close", False),
    ("compiler_sha256", "c" * 64), ("passes", 3), ("returncode", False)])
def test_invalid_closure(subject, field, value):
    def invalid(work, pin):
        return dict(success(work, pin), **{field: value})
    with pytest.raises(ValueError, match="closure"):
        compilation.compile_or_recover(subject, PIN, invalid)
    assert not (attempt_one() / "receipt.json").exists()
    with pytest.raises(ValueError, match="uncertain"):
        compilation.compile_or_recover(subject, PIN, forbidden, retake=True)


@pytest.mark.parametrize("field,value", [("pdf_sha256", "c" * 64), ("pdf_bytes", 1), ("pages", 2)])
def test_pdf_identity_and_pages(subject, field, value):
    def invalid(work, pin):
        return dict(success(work, pin), **{field: value})
    with pytest.raises(ValueError, match="compiled PDF"):
        compilation.compile_or_recover(subject, PIN, invalid)
    assert not (attempt_one() / "receipt.json").exists()


@pytest.mark.parametrize("kind", ["invalid", "encrypted", "repaired"])
def test_pdf_structure(subject, kind):
    def invalid(work, pin):
        data = b"not a PDF" if kind == "invalid" else pdf_bytes(encrypted=kind == "encrypted")
        if kind == "repaired":
            data = data[:data.rfind(b"startxref")]
        (work / "document.pdf").write_bytes(data)
        return closure(pin, pdf=data)
    with pytest.raises((ValueError, RuntimeError)):
        compilation.compile_or_recover(subject, PIN, invalid)
    assert not (attempt_one() / "receipt.json").exists()


@pytest.mark.parametrize("target", ["receipt.json", "attempt.json", "work/document.tex",
                                    "work/document.pdf", "asset"])
@pytest.mark.parametrize("missing", [False, True])
def test_persisted_tamper(subject, target, missing):
    compilation.compile_or_recover(subject, PIN, success)
    path = attempt_one() / target if target != "asset" else attempt_one() / "work" / subject.assets[0][0]
    if missing:
        path.unlink()
    else:
        path.write_bytes(b"{}")
    with pytest.raises((ValueError, OSError, KeyError, RuntimeError)):
        compilation.compile_or_recover(subject, PIN, forbidden, retake=True)


def test_inputs_changed_by_supervisor(subject):
    def invalid(work, pin):
        result = success(work, pin)
        (work / "document.tex").write_bytes(b"changed")
        return result
    with pytest.raises(ValueError, match="TeX differs"):
        compilation.compile_or_recover(subject, PIN, invalid)
    assert not (attempt_one() / "receipt.json").exists()


@pytest.mark.parametrize("change", ["tex", "asset", "pin", "digest", "duplicate"])
def test_invalid_inputs_no_reservation(subject, change):
    pin = PIN
    if change == "tex":
        subject = replace(subject, tex=b"changed")
    elif change == "asset":
        subject = replace(subject, assets=(("../escape.jpg", subject.assets[0][1]),))
    elif change == "pin":
        pin = "bad"
    elif change == "digest":
        subject = replace(subject, composition_digest="c" * 64)
    else:
        subject = replace(subject, assets=subject.assets * 2)
    with pytest.raises(ValueError):
        compilation.compile_or_recover(subject, pin, forbidden)
    assert not authority().exists()


def test_exclusive_reservation(subject):
    entered, release = Event(), Event()
    def blocked(work, pin):
        entered.set()
        assert release.wait(5)
        return success(work, pin)
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(compilation.compile_or_recover, subject, PIN, blocked)
        try:
            assert entered.wait(5)
            with pytest.raises(ValueError, match="uncertain"):
                compilation.compile_or_recover(subject, PIN, forbidden)
        finally:
            release.set()
        assert future.result().state == "COMPILED_PENDING_REVIEW"


def test_fresh_process_recovers(subject, tmp_path, monkeypatch):
    import subprocess
    import sys

    result = compilation.compile_or_recover(subject, PIN, success)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    script = f"""
from apps.document_reconstruction import RecoveredComposition
from apps.document_compilation import compile_or_recover

def forbidden(*args):
    raise AssertionError('unexpected supervisor invocation')

result = compile_or_recover({subject!r}, {PIN!r}, forbidden)
assert result.state == 'COMPILED_PENDING_REVIEW'
assert result.pdf_sha256 == {result.pdf_sha256!r}
assert result.compilation_digest == {result.compilation_digest!r}
"""
    subprocess.run([sys.executable, "-c", script], check=True, timeout=15)


def test_partial_receipt_is_not_replayed(subject):
    compilation.compile_or_recover(subject, PIN, success)
    (attempt_one() / "receipt.json").write_bytes(b'{"contract":')
    with pytest.raises(ValueError):
        compilation.compile_or_recover(subject, PIN, forbidden, retake=True)


def test_failed_closure_cannot_claim_pdf(subject):
    def invalid(work, pin):
        return dict(success(work, pin), returncode=1)
    with pytest.raises(ValueError, match="failed closure claims PDF"):
        compilation.compile_or_recover(subject, PIN, invalid)
    assert not (attempt_one() / "receipt.json").exists()


def test_input_limit_before_reservation(subject, monkeypatch):
    monkeypatch.setattr(compilation, "LIMIT", 1)
    with pytest.raises(ValueError, match="input exceeds limit"):
        compilation.compile_or_recover(subject, PIN, forbidden)
    assert not authority().exists()
