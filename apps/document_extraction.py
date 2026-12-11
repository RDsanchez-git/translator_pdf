"""Provider-neutral application boundary for extraction and preparation.

A trusted composition root selects and configures the extractor. Its adapter
owns native admission, resources, execution and failure handling. This entry
does not grant a physical execution permit or scientific approval.
"""
from collections.abc import Callable
from hashlib import sha256

from core.chunking.document_preparation import PreparedDocument, prepare_observed_document
from core.extraction.document_evidence import ExtractionEvidence


def extract_and_prepare(
    source: bytes,
    extract: Callable[[bytes], ExtractionEvidence],
    *,
    expected_profile: str,
    scientific_problems: tuple[str, ...] = (),
) -> PreparedDocument:
    """Consume one selected producer; never choose a fallback or repeat an effect.

    The returned evidence must belong to this source and selected profile.
    Content digests check integrity, not the authenticity of a producer or the
    scientific sufficiency of its observations. Native admission stays in the
    adapter; no native schema or physical runtime is assumed here.
    """
    if not source or not isinstance(expected_profile, str) or not expected_profile.strip():
        raise ValueError("explicit source and extraction profile required")
    evidence = extract(source)
    if evidence.profile != expected_profile:
        raise ValueError("extraction profile mismatch")
    if evidence.source.data != source or evidence.source.sha256 != sha256(source).hexdigest():
        raise ValueError("extraction source identity mismatch")
    for blob in (evidence.receipt, evidence.native, evidence.materialized,
                 *(asset.evidence for asset in evidence.assets)):
        if sha256(blob.data).hexdigest() != blob.sha256:
            raise ValueError("extraction evidence digest mismatch")
    return prepare_observed_document(evidence, scientific_problems=scientific_problems)
