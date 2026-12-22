"""Synthetic paired alternatives. No model, compiler or scientific approval."""
from dataclasses import replace

import pytest

from core.chunking.protected_unit import (
    ProtectedUnit, RestoredSpan, RestoredUnit, SelectedPiece, UnitPiece,
    combine_continued_units, protect_variables,
)
from core.chunking.translation_quality import numeric_warnings
from infra.adapters.index_translate_unit import prepare_objective, restore_objective

pytestmark = pytest.mark.unit
LOC = "/pages/0/blocks/0"


def unit(text, locator=LOC):
    piece = UnitPiece(SelectedPiece(locator + "/content/0", 0, len(text), text), "text", text, None)
    return ProtectedUnit("a" * 64, "b" * 64, "c" * 64, locator, (piece,))


def assess(source, target):
    original = unit(source)
    result = RestoredUnit(original.digest, "d" * 64, (RestoredSpan("text", target),))
    return numeric_warnings(original, result)


@pytest.mark.parametrize("source,target", [
    ("12.5%", "12,5 %"), ("10 percent", "10 por ciento"),
    ("1,250.50", "1.250,50"), ("1,250,000", "1\u202f250\u00a0000"),
    ("-0.035", "−0,035"), ("+0.001", "+0,001"), ("5.00", "5,00"),
    ("1.5e-3", "1,5 × 10^−3"), ("50mg", "50 mg"), ("2 μg", "2 µg"),
    ("10–20", "10 a 20"), ("-10 to -5", "-10 a -5"),
    ("0.25", ",25"), ("10.2 mg/kg", "10,2 mg/kg"),
    ("See 2021.", "Véase 2021."), ("p < 0.05", "p < 0,05"),
    ("1,250", "1,250"), ("1.234.567,89", "1,234,567.89"),
    ("Section 3.2.1", "Sección 3.2.1"),
    ("1.5e-3", "1,5 × 10⁻³"), ("50 mg", "50\u00a0mg"),
    ("No measurements.", "Sin mediciones."),
])
def test_equivalent(source, target):
    assert assess(source, target) == ()


@pytest.mark.parametrize("source,target,reason", [
    ("Section 3.2.1", "Sección 3.2.2", "FORMAT"),
    ("1.5 × 10⁻³", "1,5 × 10⁻²", "VALUE"),
    ("125", "152", "VALUE"), ("12.5%", "125 %", "VALUE"),
    ("12.5%", "12,5", "UNIT"), ("50mg", "50kg", "UNIT"),
    ("50 mL", "50 L", "UNIT"), ("37 °C", "37 °F", "UNIT"),
    ("1 mW", "1 MW", "UNIT"), ("1 mg/kg", "1 mg", "UNIT"),
    ("1.5e-3", "1,5e-2", "VALUE"), ("−0.035", "0,035", "SIGN"),
    ("0", "-0", "SIGN"), ("+3", "3", "SIGN"),
    ("10–20", "20–10", "VALUE"), ("5.00", "5", "PRECISION"),
    ("1,250.50", "1250,5", "PRECISION"), ("1,250", "1.250", "FORMAT"),
    ("1,2.30", "12,30", "FORMAT"), ("01", "1", "FORMAT"),
    ("125", "ciento veinticinco", "COUNT"), ("5 and 5", "5", "COUNT"),
    ("5", "5 y 5", "COUNT"), ("20 and 40", "40 y 20", "ORDER"),
    ("< 0.05", "> 0,05", "RELATION"), ("95%", "95‰", "UNIT"),
    ("1e999999999", "0", "FORMAT"), ("9" * 10000, "1", "FORMAT"),
    ("123456789012345678901234567891", "123456789012345678901234567892", "VALUE"),
])
def test_change_or_uncertainty(source, target, reason):
    assert assess(source, target) == (f"[R5-NUM-{reason}] {LOC}",)


@pytest.mark.parametrize("source,response,code", [
    ("The value was -50 mg.", "El valor fue {v0}.", "SIGN"),
    ("The value was 50 mg.", "El valor fue -{v0}.", "SIGN"),
    ("The value was -50 mg.", "El valor fue -{v0}.", None),
    ("The value was 50 mg.", "El valor fue {v0} 100.", "COUNT"),
    ("The dose was 50 mg in 2021 and 25 mg in 2022.",
     "La dosis fue {v0} en 2022 y {v1} en 2021.", "ORDER"),
    ("See Figure 3.", "Ver Figura {v0}.", None),
    ("See ROUGE-1/2/L [45].", "Ver {v0} {v1}.", None),
])
def test_marker_boundaries(source, response, code):
    prepared = protect_variables(unit(source))
    objective = prepare_objective(prepared)
    result = restore_objective(objective, response, objective.digest)
    assert numeric_warnings(prepared, result) == (() if code is None else (f"[R5-NUM-{code}] {LOC}",))
    with pytest.raises(ValueError, match="identity mismatch"):
        numeric_warnings(prepared, replace(result, unit_digest="0" * 64))


def test_continuation_keeps_both_locations_and_ordered_findings():
    other = "/pages/1/blocks/0"
    prepared = combine_continued_units((unit("The rate was"), unit("12.5% in 2022.", other)))
    objective = prepare_objective(prepared)
    result = restore_objective(objective, "Fue 125 en 2023.", objective.digest)
    assert numeric_warnings(prepared, result) == (
        f"[R5-NUM-UNIT] {LOC}, {other}", f"[R5-NUM-VALUE] {LOC}, {other}")
