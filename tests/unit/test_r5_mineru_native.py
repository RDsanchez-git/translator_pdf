"""Focal native interface witnesses; fake parser, no model invocation."""
import hashlib
import json

import pytest

from infra.adapters.mineru_native import CaptureError, ExclusiveWriter, capture_native

pytestmark = pytest.mark.unit
SOURCE = b"synthetic source, physical admission performed by caller"
PIN = hashlib.sha256(SOURCE).hexdigest()


class Result:
    def __init__(self, pages=1):
        self.doc = {"schema": "docvortex.middle", "schema_version": "2.0",
                    "is_full_document": True, "pages": [{"page_idx": i} for i in range(pages)]}

    def to_json(self):
        return json.dumps(self.doc)

    def save(self, writer):
        writer.write_string("middle_json.json", self.to_json())
        writer.write_string("markdown.md", "synthetic")
        writer.write_string("structured_content.json", "{}")


class Parser:
    def __init__(self, result=None, fail=False):
        self.result = result or Result()
        self.fail = fail
        self.calls = 0
        self.closed = False

    def parse(self, path, *, page_range=""):
        assert path.read_bytes() == SOURCE and page_range == ""
        self.calls += 1
        if self.fail:
            raise RuntimeError("parse failed")
        return self.result

    def close(self):
        self.closed = True


def reader(payload):
    result = Result()
    result.doc = json.loads(payload)
    return result


def run(tmp_path, parser, **kwargs):
    args = dict(parser=parser, reader=reader, source=SOURCE, expected_sha256=PIN,
                expected_pages=1, output=tmp_path / "capture")
    args.update(kwargs)
    capture_native(**args)


def test_capture_once_and_native_roundtrip(tmp_path):
    parser = Parser()
    calls = []
    def read(payload):
        calls.append(payload)
        return reader(payload)
    run(tmp_path, parser, reader=read)
    assert parser.calls == 1 and parser.closed and len(calls) == 1
    assert (tmp_path / "capture/native_middle.json").read_text() == parser.result.to_json()


def test_wrong_source_does_not_parse(tmp_path):
    parser = Parser()
    with pytest.raises(CaptureError, match="source identity"):
        run(tmp_path, parser, expected_sha256="wrong")
    assert parser.calls == 0 and parser.closed and not (tmp_path / "capture").exists()


def test_incomplete_pages_preserve_native(tmp_path):
    parser = Parser(Result(0))
    with pytest.raises(CaptureError, match="page coverage"):
        run(tmp_path, parser)
    assert parser.closed and (tmp_path / "capture/native_middle.json").exists()


def test_roundtrip_changed_is_not_complete(tmp_path):
    parser = Parser()
    with pytest.raises(CaptureError, match="roundtrip changed"):
        run(tmp_path, parser, reader=lambda _: Result(2))
    assert parser.closed and (tmp_path / "capture/official/middle_json.json").exists()


def test_parse_failure_preserves_snapshot_and_closes(tmp_path):
    parser = Parser(fail=True)
    with pytest.raises(RuntimeError, match="parse failed"):
        run(tmp_path, parser)
    assert parser.closed and (tmp_path / "capture/source.pdf").read_bytes() == SOURCE


def test_writer_rejects_escape_and_overwrite(tmp_path):
    writer = ExclusiveWriter(tmp_path / "official")
    with pytest.raises(CaptureError, match="output path"):
        writer.write("../escape", b"x")
    writer.write("images/a.jpg", b"x")
    with pytest.raises(FileExistsError):
        writer.write("images/a.jpg", b"y")
    assert (tmp_path / "official/images/a.jpg").read_bytes() == b"x"


def test_export_failure_preserves_native_and_closes(tmp_path):
    class FailedExport(Result):
        def save(self, writer):
            writer.write_string("middle_json.json", self.to_json())
            raise RuntimeError("export failed")

    parser = Parser(FailedExport())
    with pytest.raises(RuntimeError, match="export failed"):
        run(tmp_path, parser)
    assert parser.closed and (tmp_path / "capture/native_middle.json").exists()
    assert (tmp_path / "capture/official/middle_json.json").exists()


def test_review_rejects_wrong_aggregate_digest(tmp_path):
    from tools.evaluation.review_r5_native_capture import review, EvidenceError

    aggregate = tmp_path / "aggregate.json"
    aggregate.write_text('{}', encoding="utf-8")
    with pytest.raises(EvidenceError, match="aggregate identity mismatch"):
        review(tmp_path, SOURCE, PIN, aggregate, "wrong")


def test_review_rejects_unconfirmed_supervisor(tmp_path):
    from tools.evaluation.review_r5_native_capture import review, EvidenceError

    aggregate = tmp_path / "aggregate.json"
    aggregate.write_text('{"status":"STOPPED","errors":[]}', encoding="utf-8")
    pin = hashlib.sha256(aggregate.read_bytes()).hexdigest()
    with pytest.raises(EvidenceError, match="supervisor not complete"):
        review(tmp_path, SOURCE, PIN, aggregate, pin)


def test_physical_reader_rejects_empty_password_encryption():
    import fitz
    from infra.adapters.mineru_middle import EvidenceError, _physical_pages

    with fitz.open() as doc:
        doc.new_page()
        source = doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256,
                            owner_pw="owner-password", user_pw="")
    with pytest.raises(EvidenceError, match="PDF must be readable and unencrypted"):
        _physical_pages(source)
