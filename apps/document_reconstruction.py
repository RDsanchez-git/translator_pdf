"""Application boundary for reconstruction from confirmed local R5 effects.

No dispatch, compiler invocation, publication or new persistence authority.
The trusted caller supplies admitted evidence and independently pinned records.
"""
from dataclasses import asdict, dataclass

from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import PreparedDocument
from core.chunking.translation_quality import numeric_warnings, prose_warnings, polarity_warnings
from core.extraction.document_evidence import image_suffix
from core.chunking.protected_unit import identity, require
from core.compiler.rendering.document_latex import (
    CaptionAlignment, CaptionSize, DocumentClass, Margins, Navigation, Orientation, PageNumbering,
    PageStyle, Paper, render_document,
)


@dataclass(frozen=True, slots=True)
class RecoveredComposition:
    confirmed_input_digest: str
    composition_digest: str
    tex: bytes
    assets: tuple[tuple[str, bytes], ...]
    scientific_problems: tuple[str, ...]


def recover_composition(
    document: PreparedDocument,
    measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes,
    mandates: tuple[tuple[bytes, str], ...],
    *,
    paper: Paper = "a4",
    orientation: Orientation = "portrait",
    font_size: int = 11,
    margin_mm: Margins = 25,
    navigation: Navigation = "flat",
    binding_mm: int = 0,
    two_sided: bool = False,
    page_style: PageStyle = "plain",
    page_numbering: PageNumbering = "arabic",
    caption_alignment: CaptionAlignment = "normal",
    caption_size: CaptionSize = "small",
    document_class: DocumentClass = "article",
) -> RecoveredComposition:
    """Rebuild from durable confirmations; failure never grants a dispatch permit."""
    objectives = prep.prepare_document_objectives(document)
    requests = effect.authority_requests(document, measurements, vocabulary_json, mandates)
    restored = effect.recover_document(document, measurements, vocabulary_json, mandates)
    effects = tuple(effect.effect_digest(request) for request in requests)
    tex = render_document(
        document, restored, tuple(o.digest for o in objectives),
        paper=paper, orientation=orientation, font_size=font_size,
        margin_mm=margin_mm, navigation=navigation, binding_mm=binding_mm,
        two_sided=two_sided, page_style=page_style, page_numbering=page_numbering,
        caption_alignment=caption_alignment, caption_size=caption_size, document_class=document_class,
    ).encode("utf-8")
    assets: dict[str, bytes] = {}
    for asset in document.evidence.assets:
        name = "assets/" + asset.evidence.sha256 + image_suffix(asset.evidence.data)
        require(name not in assets or assets[name] == asset.evidence.data,
                "conflicting asset identity")
        assets[name] = asset.evidence.data
    files = tuple(sorted(assets.items()))
    confirmed = identity({
        "contract": "r5.confirmed-composition-input.v1",
        "source": document.evidence.source.sha256,
        "native": document.evidence.native.sha256,
        "reference": document.reference_sha256,
        "decisions": [asdict(b.decision) for b in document.blocks],
        "effects": effects,
        "candidates": [r.digest for r in requests],
        "mandates": [pin for _, pin in mandates],
        "restored": [asdict(u) for u in restored],
        "assets": [(a.path, a.evidence.sha256) for a in document.evidence.assets],
        "scientific_problems": document.scientific_problems,
    })
    composition = identity({
        "contract": "r5.recovered-composition.v1",
        "confirmed_input": confirmed,
        "tex": prep.sha(tex),
        "assets": [(name, prep.sha(data)) for name, data in files],
    })
    # Recompute diagnostics from admitted pairs on every recovery. They are
    # neither input evidence nor part of the historical compiler identity.
    findings = tuple(warning for objective, result in zip(objectives, restored, strict=True)
                     for check in (numeric_warnings, prose_warnings, polarity_warnings)
                     for warning in check(objective.unit, result))
    return RecoveredComposition(confirmed, composition, tex, files, document.scientific_problems + findings)
