"""Pure Index-Translate instTrans adaptation for one preadjudicated mixed unit.

No tokenizer, network call, receipt authority, or scientific approval.
"""
from dataclasses import dataclass

from core.chunking.protected_unit import (
    ProtectedUnit, RestoredSpan, RestoredUnit, identity, require, validate_text,
)

_MARKER = "{v0}"


@dataclass(frozen=True, slots=True)
class PreparedObjective:
    unit: ProtectedUnit
    user_message: str

    @property
    def digest(self) -> str:
        return identity({"contract": "r5.index-translate.instTrans.v1",
                         "unit_digest": self.unit.digest, "role": "user", "content": self.user_message})


def prepare_objective(unit: ProtectedUnit) -> PreparedObjective:
    """Use an admitted unit from prepare_unit; one occurrence is accredited."""
    math = tuple(p for p in unit.pieces if p.kind == "math")
    require(len(math) == 1 and math[0].occurrence == 0, "T2 requires one protected occurrence")
    source = "".join(_MARKER if p.kind == "math" else p.selection.adjudicated for p in unit.pieces)
    message = (
        "请将以下英语文本翻译成西班牙语，并且严格遵循所有约束要求。\n\n"
        f"【源文】\n{source}\n\n"
        "【约束要求】\n1. 【硬性要求】保留原文中的占位符 {v0}，不得修改、遗漏或重复，并保持其在译文中的语义关系。\n\n"
        "只输出译文，不要有任何额外说明。"
    )
    return PreparedObjective(unit, message)


def restore_objective(objective: PreparedObjective, response: str,
                      expected_objective_digest: str) -> RestoredUnit:
    """Caller must establish operational confirmation and response binding first.

    Structural restoration alone does not establish semantic fidelity.
    """
    require(objective == prepare_objective(objective.unit)
            and objective.digest == expected_objective_digest, "objective identity mismatch")
    require(isinstance(response, str) and response.count(_MARKER) == 1, "missing or duplicate protected occurrence")
    before, after = response.split(_MARKER)
    require(bool(before.strip() or after.strip()), "no translated prose")
    for text in (before, after):
        if text:
            validate_text(text, prose=True)
    math = next(p for p in objective.unit.pieces if p.kind == "math")
    spans: list[RestoredSpan] = []
    if before:
        spans.append(RestoredSpan("text", before))
    spans.append(RestoredSpan("math", math.selection.adjudicated, math.selection.locator, math.occurrence))
    if after:
        spans.append(RestoredSpan("text", after))
    return RestoredUnit(objective.unit.digest, objective.digest, tuple(spans))
