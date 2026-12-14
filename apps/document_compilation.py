"""Materialize one independently pinned recovered composition for development.

The trusted caller holds the specific execution authorization; this boundary
does not grant authority, dispatch translation, publish or certify the PDF.
"""
from dataclasses import dataclass
from pathlib import Path

from apps.document_reconstruction import RecoveredComposition
from core.chunking.protected_unit import require
from infra.adapters import miktex_compiler


@dataclass(frozen=True, slots=True)
class CompiledDocument:
    confirmed_input_digest: str
    composition_digest: str
    artifact: miktex_compiler.CompiledArtifact
    scientific_problems: tuple[str, ...]


def compile_document(composition: RecoveredComposition, expected_composition_digest: str,
                     workspace: Path, compiler: Path) -> CompiledDocument:
    require(isinstance(composition, RecoveredComposition)
            and composition.composition_digest == expected_composition_digest,
            "composition pin differs")
    artifact = miktex_compiler.materialize(
        composition.confirmed_input_digest, expected_composition_digest,
        composition.tex, composition.assets, workspace, compiler)
    return CompiledDocument(composition.confirmed_input_digest, expected_composition_digest,
                            artifact, composition.scientific_problems)
