"""Immutable extraction observations; not a second canonical document or AST."""
from dataclasses import dataclass
from typing import Literal

Box = tuple[float, float, float, float]
BlockRole = Literal[
    "text", "document_title", "heading", "reference", "header", "footer",
    "page_number", "aside", "footnote", "caption", "figure", "chart",
    "table", "visual_body", "equation", "code",
]


@dataclass(frozen=True, slots=True)
class EvidenceBlob:
    sha256: str
    data: bytes


@dataclass(frozen=True, slots=True)
class ObservedPage:
    number: int
    width_pt: float
    height_pt: float


@dataclass(frozen=True, slots=True)
class ObservedSpan:
    locator: str
    kind: Literal["text", "math", "code"]
    text: str
    styles: tuple[str, ...]
    link_target: str | None
    bbox: Box | None = None


@dataclass(frozen=True, slots=True)
class ObservedBlock:
    locator: str
    parent: str | None
    page_number: int
    native_index: int | None
    native_kind: str
    role: BlockRole
    bbox: Box | None
    reported_level: int | None
    reported_continuation: bool | None
    spans: tuple[ObservedSpan, ...]
    literal: str | None
    asset_path: str | None
    reported_anchor: str | None


@dataclass(frozen=True, slots=True)
class DerivedAsset:
    path: str
    evidence: EvidenceBlob


@dataclass(frozen=True, slots=True)
class ExtractionEvidence:
    """Observations only: roles/relations are not adjudicated scientific truth.

    No generation authority, durable publication, translation decision, or
    scientific admission is conferred by successful adaptation.
    """
    profile: str
    source: EvidenceBlob
    receipt: EvidenceBlob
    native: EvidenceBlob
    materialized: EvidenceBlob
    pages: tuple[ObservedPage, ...]
    blocks: tuple[ObservedBlock, ...]
    assets: tuple[DerivedAsset, ...]
