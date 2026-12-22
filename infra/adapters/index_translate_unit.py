"""Pure Index-Translate adaptation for an explicitly prepared linguistic unit.

No tokenizer, network call, receipt authority, or scientific approval.
"""
from dataclasses import dataclass
import re

from core.chunking import prose_math
from core.chunking.protected_unit import (
    PROTECTED_PROSE, ContinuedUnit, ProtectedUnit, RestoredSpan, RestoredUnit,
    STYLE_BOUNDARIES, validate_style_ranges, identity, require, validate_text, validate_visual_references,
)

_PROTECTED = ("math", "link", "subscript", "superscript", "literal", *STYLE_BOUNDARIES)
_MARKER = re.compile(r"\{v[0-9]+\}")


def _marker(index: int) -> str:
    return "{v" + str(index) + "}"


@dataclass(frozen=True, slots=True)
class PreparedObjective:
    unit: ProtectedUnit
    user_message: str

    @property
    def digest(self) -> str:
        return identity({"contract": "r5.index-translate.instTrans.v1",
                         "unit_digest": self.unit.digest, "role": "user", "content": self.user_message})


def prepare_objective(unit: ProtectedUnit) -> PreparedObjective:
    """Use the simple native instruction or explicit protected occurrences."""
    protected = tuple(p for p in unit.pieces if p.kind in _PROTECTED)
    require(all(type(p.occurrence) is int and p.occurrence == i for i, p in enumerate(protected)),
            "invalid protected occurrences")
    require(any(p.kind == "text" and p.selection.adjudicated.strip() for p in unit.pieces),
            "no source prose")
    source_parts: list[str] = []
    joins = frozenset(unit.joins) if isinstance(unit, ContinuedUnit) else frozenset()
    if isinstance(unit, ContinuedUnit):
        require(tuple(sorted(joins)) == unit.joins and len(unit.members) == len(joins) + 1
                and bool(joins) and all(0 < index < len(unit.pieces) for index in joins),
                "invalid continuation boundaries")
    for index, piece in enumerate(unit.pieces):
        if piece.kind in STYLE_BOUNDARIES:
            require(piece.selection.start == piece.selection.end and piece.raw == piece.selection.adjudicated == "",
                    "invalid style boundary")
        else:
            validate_text(piece.selection.adjudicated, prose=piece.kind == "text")
        if piece.kind in _PROTECTED:
            occurrence = piece.occurrence
            if occurrence is None:
                raise ValueError("missing protected occurrence")
            rendered = _marker(occurrence)
        else:
            require(piece.kind == "text" and piece.occurrence is None, "invalid prose occurrence")
            rendered = piece.selection.adjudicated
        if index in joins:
            # Use the effective message boundary, not the protected literal.
            if not source_parts[-1][-1].isspace() and not rendered[0].isspace():
                source_parts.append(" ")
        source_parts.append(rendered)
    source = "".join(source_parts)
    if not protected:
        message = "请将以下英语文本翻译为西班牙语，直接输出翻译结果，不要进行任何解释。\n\n" + source
    else:
        markers = ", ".join(_marker(i) for i in range(len(protected)))
        message = (
            "请将以下英语文本翻译成西班牙语，并且严格遵循所有约束要求。\n\n"
            f"【源文】\n{source}\n\n"
            f"【约束要求】\n1. 【硬性要求】保留原文中的占位符 {markers}，不得修改、遗漏或重复，并保持其在译文中的语义关系。\n\n"
            "只输出译文，不要有任何额外说明。"
        )
    return PreparedObjective(unit, message)


def restore_objective(objective: PreparedObjective, response: str,
                      expected_objective_digest: str) -> RestoredUnit:
    """Caller establishes operational confirmation first; no semantic adjudication."""
    require(objective == prepare_objective(objective.unit)
            and objective.digest == expected_objective_digest, "objective identity mismatch")
    require(isinstance(response, str), "invalid response text")
    protected = tuple(p for p in objective.unit.pieces if p.kind in _PROTECTED)
    matches = tuple(_MARKER.finditer(response))
    require(tuple(m.group() for m in matches) == tuple(_marker(i) for i in range(len(protected))),
            "missing, duplicate, foreign or reordered protected occurrence")
    if any(p.kind in ("math", "literal") and (PROTECTED_PROSE.search(p.raw) or prose_math.structured(p.raw))
           for p in protected):
        prose = _MARKER.sub(" ", response)
        require(not PROTECTED_PROSE.search(prose) and not any(prose_math.candidates(prose)),
                "unexpected unprotected variable")
    spans: list[RestoredSpan] = []
    offset = 0
    for match, piece in zip(matches, protected):
        before = response[offset:match.start()]
        if before:
            validate_text(before, prose=True)
            spans.append(RestoredSpan("text", before))
        spans.append(RestoredSpan(piece.kind, piece.selection.adjudicated, piece.selection.locator, piece.occurrence))
        offset = match.end()
    after = response[offset:]
    if after:
        validate_text(after, prose=True)
        spans.append(RestoredSpan("text", after))
    require(any(s.kind == "text" and s.text.strip() for s in spans), "no translated prose")
    validate_style_ranges(tuple(spans))
    validate_visual_references(objective.unit, tuple(spans))
    return RestoredUnit(objective.unit.digest, objective.digest, tuple(spans))
