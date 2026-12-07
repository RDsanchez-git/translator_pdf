"""Document preparation over admitted evidence, without scientific adjudication or I/O."""
from dataclasses import dataclass
import re
from typing import Literal

from core.chunking.protected_unit import ProtectedUnit, SelectedPiece, prepare_block_unit, require
from core.extraction.document_evidence import ExtractionEvidence, ObservedBlock

BlockAction = Literal["translate", "preserve", "group", "unresolved"]
_ACTIONS = frozenset(("translate", "preserve", "group", "unresolved"))
_LINGUISTIC = frozenset(("text", "document_title", "heading", "reference", "header",
                         "footer", "aside", "footnote", "caption"))
_GROUPS = frozenset(("figure", "chart", "table"))


@dataclass(frozen=True, slots=True)
class BlockDecision:
    locator: str
    action: BlockAction
    reason: str


@dataclass(frozen=True, slots=True)
class PreparedBlock:
    decision: BlockDecision
    unit: ProtectedUnit | None


@dataclass(frozen=True, slots=True)
class PreparedDocument:
    evidence: ExtractionEvidence
    reference_sha256: str
    blocks: tuple[PreparedBlock, ...]
    problems: tuple[str, ...]
    scientific_problems: tuple[str, ...] = ()

    def require_complete_units(self) -> tuple[ProtectedUnit, ...]:
        """Require complete mechanical preparation; not scientific admission or a dispatch permit."""
        require(not self.problems and all(b.decision.action != "unresolved" for b in self.blocks),
                "unresolved document content")
        units = tuple(b.unit for b in self.blocks if b.unit is not None)
        require(bool(units), "no linguistic objectives")
        return units


def prepare_document(evidence: ExtractionEvidence, *, source_sha256: str, native_sha256: str,
                     reference_sha256: str, decisions: tuple[BlockDecision, ...],
                     problems: tuple[str, ...], scientific_problems: tuple[str, ...] = ()) -> PreparedDocument:
    """Caller pins the complete development reference and admits evidence once.

    Decisions are explicit, not inferred from the observed roles. This checks
    N-to-preparation coverage only, never physical PDF-to-N completeness.
    """
    require(all(re.fullmatch(r"[0-9a-f]{64}", value) is not None
                for value in (source_sha256, native_sha256, reference_sha256)), "invalid identity")
    require(source_sha256 == evidence.source.sha256 and native_sha256 == evidence.native.sha256,
            "source/native identity mismatch")
    require(all(isinstance(p, str) and bool(p.strip()) for p in problems), "invalid document problem")
    require(all(isinstance(p, str) and bool(p.strip()) for p in scientific_problems),
            "invalid scientific problem")
    require(bool(evidence.pages) and tuple(p.number for p in evidence.pages)
            == tuple(range(1, len(evidence.pages) + 1)), "invalid document pages")
    require(bool(evidence.blocks) and tuple(d.locator for d in decisions)
            == tuple(b.locator for b in evidence.blocks), "block decision coverage/order mismatch")
    seen: dict[str, ObservedBlock] = {}
    locators: set[str] = set()
    children: dict[str, list[ObservedBlock]] = {}
    asset_paths = {a.path for a in evidence.assets}
    require(len(asset_paths) == len(evidence.assets)
            and asset_paths == {b.asset_path for b in evidence.blocks if b.asset_path is not None},
            "document asset coverage mismatch")
    for block in evidence.blocks:
        require(bool(block.locator) and block.locator not in locators, "duplicate document locator")
        locators.add(block.locator)
        require(1 <= block.page_number <= len(evidence.pages), "invalid block page")
        if block.parent is not None:
            parent = seen.get(block.parent)
            if parent is None or parent.page_number != block.page_number:
                raise ValueError("[R5-UNIT-001] orphan or cross-page parent")
            require(parent.role in _GROUPS, "unsupported parent role")
            children.setdefault(parent.locator, []).append(block)
        seen[block.locator] = block
        for span in block.spans:
            require(bool(span.locator) and span.locator not in locators, "duplicate document locator")
            locators.add(span.locator)

    prepared: list[PreparedBlock] = []
    for block, decision in zip(evidence.blocks, decisions):
        require(decision.action in _ACTIONS and isinstance(decision.reason, str)
                and bool(decision.reason.strip()), "invalid block decision")
        descendants = children.get(block.locator, [])
        unit = None
        if decision.action == "group":
            require(block.role in _GROUPS and bool(descendants) and not block.spans
                    and block.literal is None and block.asset_path is None,
                    "unsupported group disposition")
            require(sum(c.role == "visual_body" for c in descendants) == 1
                    and all(c.role in ("visual_body", "caption", "footnote") for c in descendants),
                    "unsupported group children")
        elif decision.action == "preserve":
            visual = (block.role in ("visual_body", "equation") and block.asset_path is not None
                      and block.literal is not None and not block.spans)
            folio = (block.role == "page_number" and block.literal is None and block.asset_path is None
                     and bool(block.spans) and all(s.kind == "text" and s.link_target is None
                                                   for s in block.spans))
            require(not descendants and (visual or folio), "unsupported preserve disposition")
        elif decision.action == "translate":
            require(block.role in _LINGUISTIC and not descendants and block.literal is None
                    and block.asset_path is None and block.reported_continuation is not True,
                    "unsupported translate disposition")
            selection = tuple(SelectedPiece(s.locator, 0, len(s.text), s.text) for s in block.spans)
            unit = prepare_block_unit(block, source_sha256=source_sha256, native_sha256=native_sha256,
                                      reference_sha256=reference_sha256, selection=selection,
                                      require_math=False, allow_literal_links=True, allow_literal_subscripts=True)
        prepared.append(PreparedBlock(decision, unit))
    return PreparedDocument(evidence, reference_sha256, tuple(prepared), problems, scientific_problems)
