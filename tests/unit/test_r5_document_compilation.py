"""Synthetic application wiring; no Windows compiler execution."""
from dataclasses import replace

import pytest

from apps.document_compilation import compile_document
from apps.document_reconstruction import recover_composition
from infra.adapters import miktex_compiler as compiler
from tests.unit.test_r5_document_reconstruction import confirmed_document, snapshot  # noqa: F401

pytestmark = pytest.mark.unit


def test_compile_document_preserves_custody(confirmed_document, tmp_path, monkeypatch):
    args, folder, calls = confirmed_document
    composition = recover_composition(*args)
    before = snapshot(folder)
    root, exe = tmp_path / "compile", tmp_path / "pdflatex.exe"
    artifact = compiler.CompiledArtifact(root / "work/document.pdf", "a" * 64, 25, 1, 1, False)
    invoked = []

    def materialize(*received):
        invoked.append(received)
        return artifact

    monkeypatch.setattr(compiler, "materialize", materialize)
    result = compile_document(composition, composition.composition_digest, root, exe)
    assert result.artifact == artifact
    assert result.confirmed_input_digest == composition.confirmed_input_digest
    assert result.composition_digest == composition.composition_digest
    assert result.scientific_problems == composition.scientific_problems
    assert invoked == [(composition.confirmed_input_digest, composition.composition_digest,
                        composition.tex, composition.assets, root, exe)]
    assert snapshot(folder) == before and len(calls) == 1


def test_compile_wrong_pin_never_enters_adapter(confirmed_document, tmp_path, monkeypatch):
    args, folder, calls = confirmed_document
    composition = recover_composition(*args)
    before = snapshot(folder)
    monkeypatch.setattr(compiler, "materialize", lambda *a: pytest.fail("effect entered"))
    with pytest.raises(ValueError, match="composition pin"):
        compile_document(composition, "0" * 64, tmp_path / "new", tmp_path / "pdflatex.exe")
    assert snapshot(folder) == before and len(calls) == 1


@pytest.mark.parametrize("field,value", [("tex", b"changed"), ("assets", (("../bad", b"x"),))])
def test_compile_altered_content_rejected_before_host(confirmed_document, tmp_path, monkeypatch,
                                                       field, value):
    args, folder, calls = confirmed_document
    composition = recover_composition(*args)
    changed = replace(composition, **{field: value})
    before = snapshot(folder)
    monkeypatch.setattr(compiler.host, "require_host", lambda: pytest.fail("host entered"))
    with pytest.raises(RuntimeError, match="identity"):
        compile_document(changed, composition.composition_digest, tmp_path / "new",
                         tmp_path / "pdflatex.exe")
    assert snapshot(folder) == before and len(calls) == 1
