"""Document preparation over admitted evidence, without scientific adjudication or I/O."""
from dataclasses import asdict, dataclass, replace
import re
from typing import Literal

from core.chunking.protected_unit import (
    ProtectedUnit, SelectedPiece, combine_continued_units, identity, prepare_block_unit, protect_variables, require,
    VISUAL_REFERENCE, visual_key,
)
from core.extraction.document_evidence import ExtractionEvidence, ObservedBlock

BlockAction = Literal["translate", "preserve", "group", "unresolved", "continue"]
_ACTIONS = frozenset(("translate", "preserve", "group", "unresolved", "continue"))
_LINGUISTIC = frozenset(("text", "document_title", "heading", "header",
                         "footer", "aside", "footnote", "caption"))
_GROUPS = frozenset(("figure", "chart", "table", "code"))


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
        if block.role in ("caption", "visual_body"):
            require(block.parent is not None, "visual parent mismatch")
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
    continuations: dict[int, list[ProtectedUnit]] = {}
    leader: int | None = None
    for index, (block, decision) in enumerate(zip(evidence.blocks, decisions)):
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
            reference = (block.role == "reference" and block.parent is None
                         and block.literal is None and block.asset_path is None
                         and any(s.text.strip() for s in block.spans))
            listing = (block.role == "code" and block.parent is None) or (
                block.role == "visual_body" and block.parent is not None
                and seen[block.parent].role == "code")
            code = (listing and not block.spans
                    and block.literal is None and block.bbox is not None
                    and block.asset_path == f"code/{index}.png")
            require(not descendants and (code if listing else visual or folio or reference),
                    "unsupported preserve disposition")
        elif decision.action in ("translate", "continue"):
            require(block.role in _LINGUISTIC and not descendants and block.literal is None
                    and block.asset_path is None, "unsupported translate disposition")
            if decision.action == "translate":
                require(block.reported_continuation is not True, "unsupported translate disposition")
                leader = len(prepared)
            else:
                require(block.role == "text" and block.parent is None
                        and block.reported_continuation is True, "unsupported continuation disposition")
                previous = len(prepared) - 1
                if previous >= 0 and evidence.blocks[previous].role == "page_number":
                    folio = evidence.blocks[previous]
                    require(prepared[previous].decision.action == "preserve" and folio.parent is None
                            and folio.page_number == block.page_number - 1, "invalid continuation folio")
                    previous -= 1
                require(previous >= 0, "orphan continuation")
                predecessor = evidence.blocks[previous]
                require(predecessor.role == "text" and predecessor.parent is None
                        and predecessor.page_number == block.page_number - 1
                        and prepared[previous].decision.action in ("translate", "continue"),
                        "invalid continuation predecessor")
            selection = tuple(SelectedPiece(s.locator, 0, len(s.text), s.text) for s in block.spans)
            unit = prepare_block_unit(block, source_sha256=source_sha256, native_sha256=native_sha256,
                                      reference_sha256=reference_sha256, selection=selection,
                                      require_math=False, allow_literal_links=True, allow_literal_subscripts=True)
            if decision.action == "continue":
                if leader is None:
                    raise ValueError("[R5-UNIT-001] missing continuation leader")
                initial = prepared[leader].unit
                if initial is None:
                    raise ValueError("[R5-UNIT-001] missing continuation unit")
                continuations.setdefault(leader, [initial]).append(unit)
                unit = None
        prepared.append(PreparedBlock(decision, unit))
    for index, fragments in continuations.items():
        prepared[index] = replace(prepared[index], unit=combine_continued_units(tuple(fragments)))
    prepared = [replace(b, unit=protect_variables(b.unit)) if b.unit is not None else b for b in prepared]
    return PreparedDocument(evidence, reference_sha256, tuple(prepared), problems, scientific_problems)


def _relation_warnings(blocks: tuple[ObservedBlock, ...]) -> tuple[str, ...]:
    """Compare claims jointly within a page. Neither numbering nor proximity assigns ownership."""
    groups = {b.locator: b.role for b in blocks if b.role in _GROUPS}
    claims: dict[tuple[int, str, str], set[str]] = {}
    labels: dict[str, set[tuple[int, str, str]]] = {}
    warnings: list[str] = []
    for b in blocks:
        if b.role not in ("caption", "heading", "text", "footnote"):
            continue
        text = "".join(s.text if s.kind == "text" else "|" for s in b.spans).lstrip()
        label = VISUAL_REFERENCE.match(text)
        if b.role != "caption":
            if label and re.match(r"[:.]\s", text[label.end():]):
                warnings.append(f"Posible leyenda fuera de su función en {b.locator}")
            continue
        if not label:
            if re.match(r"[0-9]+(?:\.[0-9]+){2,}\s+\w", text):
                warnings.append(f"Posible título dentro de una leyenda en {b.locator}")
            continue
        if b.parent is None or b.parent not in groups:
            continue  # Structural validation rejects this independently.
        family, number = visual_key(label)
        if (family == "table") != (groups[b.parent] == "table"):
            warnings.append(f"Tipo de leyenda y grupo en conflicto en {b.locator}")
        key = (b.page_number, family, number)
        labels.setdefault(b.parent, set()).add(key)
        claims.setdefault(key, set()).add(b.parent)
    for parent, keys in labels.items():
        if len(keys) > 1:
            warnings.append(f"Varios identificadores visuales en {parent}")
        if any(len(claims[key]) > 1 for key in keys):
            warnings.append(f"Identificador visual compartido entre grupos en {parent}")
    return tuple(warnings)


def prepare_observed_document(
    evidence: ExtractionEvidence, *, scientific_problems: tuple[str, ...] = (),
) -> PreparedDocument:
    """Prepare supported observed roles, without a manually authored reference.

    This is mechanical preparation, not adjudication of the extractor's claims.
    Reported continuations need independent corroboration; do not join them here.
    """
    decisions: list[BlockDecision] = []
    for block in evidence.blocks:
        action: BlockAction
        if block.role == "reference":
            # Preserve each fragment in place, even across pages. Never infer a join.
            action = "preserve"
        elif block.reported_continuation is True:
            action = "unresolved"
        elif block.role in _LINGUISTIC:
            action = "translate"
        elif block.role == "code" and block.asset_path is not None:
            action = "preserve"
        elif block.role in _GROUPS:
            action = "group"
        elif block.role in ("visual_body", "equation", "page_number"):
            action = "preserve"
        else:
            action = "unresolved"
        decisions.append(BlockDecision(block.locator, action, "observed-role:" + action))
    warning = "Código conservado como imagen. Verificar límites del recorte con el original."
    if any(b.role == "code" for b in evidence.blocks) and warning not in scientific_problems:
        scientific_problems += (warning,)
    existing = set(scientific_problems)
    scientific_problems += tuple(w for w in _relation_warnings(evidence.blocks) if w not in existing)
    plan = identity({
        "contract": "r5.observed-preparation.v1",
        "profile": evidence.profile,
        "source": evidence.source.sha256,
        "native": evidence.native.sha256,
        "receipt": evidence.receipt.sha256,
        "materialized": evidence.materialized.sha256,
        "pages": [asdict(page) for page in evidence.pages],
        "blocks": [asdict(block) for block in evidence.blocks],
        "assets": [(asset.path, asset.evidence.sha256) for asset in evidence.assets],
        "decisions": [asdict(decision) for decision in decisions],
        "scientific_problems": scientific_problems,
    })
    return prepare_document(
        evidence, source_sha256=evidence.source.sha256, native_sha256=evidence.native.sha256,
        reference_sha256=plan, decisions=tuple(decisions), problems=(),
        scientific_problems=scientific_problems,
    )
