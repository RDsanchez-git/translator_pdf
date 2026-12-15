"""Materialize, recover or explicitly transfer a pinned development PDF.

The trusted caller holds the specific execution authorization; no translation,
implicit publication or scientific/product certification is granted here.
"""
from dataclasses import dataclass
from pathlib import Path

from apps.document_reconstruction import RecoveredComposition
from apps.lab import r5_t2_effect as effect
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


def recover_compiled_document(composition: RecoveredComposition, expected_composition_digest: str,
                              workspace: Path, report_pin: str) -> CompiledDocument:
    """Recover the original confirmed compilation without invoking native tools."""
    require(isinstance(composition, RecoveredComposition)
            and composition.composition_digest == expected_composition_digest,
            "composition pin differs")
    artifact = miktex_compiler.readmit(
        composition.confirmed_input_digest, expected_composition_digest,
        composition.tex, composition.assets, workspace, report_pin)
    return CompiledDocument(composition.confirmed_input_digest, expected_composition_digest,
                            artifact, composition.scientific_problems)


def publish_compiled_document(composition: RecoveredComposition, expected_composition_digest: str,
                              workspace: Path, report_pin: str, destination: Path) -> CompiledDocument:
    """Explicit development delivery of exact bytes, not product admission."""
    require(not destination.is_relative_to(Path.home() / effect.ROOT_NAME),
            "PDF destination overlaps translation authority")
    recovered = recover_compiled_document(composition, expected_composition_digest,
                                          workspace, report_pin)
    artifact = miktex_compiler.publish_artifact(recovered.artifact, workspace, destination)
    return CompiledDocument(recovered.confirmed_input_digest, recovered.composition_digest,
                            artifact, recovered.scientific_problems)
