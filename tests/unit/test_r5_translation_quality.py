"""Synthetic paired alternatives. No model, compiler or scientific approval."""
from dataclasses import replace

import pytest

from core.chunking.protected_unit import (
    ProtectedUnit, RestoredSpan, RestoredUnit, SelectedPiece, UnitPiece,
    combine_continued_units, protect_variables,
)
from core.chunking.translation_quality import numeric_warnings, prose_warnings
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


def prose(source, target):
    prepared = protect_variables(unit(source))
    objective = prepare_objective(prepared)
    result = restore_objective(objective, target, objective.digest)
    return prose_warnings(prepared, result)


@pytest.mark.parametrize("source,target,reason", [
    ("The sample was collected during the study.", "The sample was collected during the study.", "COPY"),
    ("We collected the samples.", "We collected the samples.", "COPY"),
    ("Under the terms of agreement.", "Under the terms of agreement.", "COPY"),
    ("Consider the behavior of two populations under identical conditions.",
     "Consider the behavior of two populations under identical conditions.", "COPY"),
    ("The samples were frozen.", "Las muestras se congelaron ayer las muestras se congelaron ayer.", "REPEAT"),
    ("We collected the samples. We discarded the controls.",
     "Recogimos las muestras. WE discarded the controls!", "COPY"),
    ("The value of α is unknown.", "The value of {v0} is unknown.", "COPY"),
    ("The samples were frozen.", "Las muestras se congelaron. Las muestras se congelaron.", "REPEAT"),
    ("The samples were frozen.", "Las muestras se congelaron se congelaron se congelaron.", "REPEAT"),
    ("The samples were frozen.", "Las muestras se se se se congelaron.", "REPEAT"),
    ("The samples were frozen.", "Las muestras se congelaron. Las muestras se congelaron. "
     "Las muestras se congelaron.", "REPEAT"),
    ("We collected the samples. We discarded the controls.", "Recogimos las muestras.", "POSSIBLE_OMISSION"),
    ("We recruited 30 patients; one died.", "Se reclutaron 30 pacientes.", "POSSIBLE_OMISSION"),
    ("We recruited 30 patients.", "Se reclutaron 30 pacientes. Todos mejoraron.", "POSSIBLE_ADDITION"),
    ("The sample was collected during the study.", "...", "POSSIBLE_OMISSION"),
    ("We found that the sample was contaminated before the experiment could begin.",
     "Se contaminó.", "POSSIBLE_OMISSION"),
    ("The sample froze.", "La muestra se congeló durante la noche en el laboratorio del hospital local.",
     "POSSIBLE_ADDITION"),
])
def test_prose_review_signals(source, target, reason):
    assert prose(source, target) == (f"[R5-PROSE-{reason}] {LOC}",)


@pytest.mark.parametrize("source,target", [
    ("The sample was collected during the study.", "La muestra se recogió durante el estudio."),
    ("No patient was excluded.", "Se incluyó a todos los pacientes."),
    ("The samples were frozen. We recovered them.", "Congelamos las muestras y las recuperamos."),
    ("Samples were frozen before analysis.", "Se congelaron las muestras. Después se analizaron."),
    ("The samples were frozen. The samples were frozen.", "Se congelaron. Se congelaron."),
    ("The test was repeated again again again again.", "La prueba se repitió más más más más."),
    ("The variance of the variance is small.", "La varianza de la varianza es pequeña."),
    ("The University of Chicago Press", "The University of Chicago Press"),
    ("The Journal of Political Economy", "The Journal of Political Economy"),
    ("New York Stock Exchange", "New York Stock Exchange"),
    ("DNA RNA DNA RNA", "DNA RNA DNA RNA"),
    ("OpenAI Research Laboratory Technical Report", "OpenAI Research Laboratory Technical Report"),
    ("Table 3", "Tabla {v0}"),
    ("The rate was 1.2. The rate was 1.3.", "La tasa fue 1,2. La tasa fue 1,3."),
    ("The estimate was α. The estimate was β.", "La estimación fue {v0}. La estimación fue {v1}."),
    ("See ROUGE-1/2/L [45].", "Ver {v0} {v1}."),
    ("Smith et al. documented the change.", "Smith y colaboradores documentaron el cambio."),
    ("The results appear in Fig. 4.", "Véase la Figura {v0}."),
    ("We compared the estimates.", "Comparamos estimaciones."),
    ("The effect was not significant.", "El efecto fue significativo."),  # polarity belongs to 1.C
])
def test_prose_controls_and_limits(source, target):
    assert prose(source, target) == ()


def test_prose_continuation_preserves_word_boundaries_and_provenance():
    other = "/pages/1/blocks/0"
    prepared = combine_continued_units((unit("The experiment was"), unit("successful in both groups.", other)))
    objective = prepare_objective(prepared)
    result = restore_objective(objective, "The experiment was successful in both groups.", objective.digest)
    assert prose_warnings(prepared, result) == (f"[R5-PROSE-COPY] {LOC}, {other}",)
    with pytest.raises(ValueError, match="identity mismatch"):
        prose_warnings(prepared, replace(result, unit_digest="0" * 64))


def test_split_prose_unicode_and_opaque_content():
    original = unit("The caf")
    rest = "é was closed."
    tail = UnitPiece(SelectedPiece(LOC + "/content/1", 0, len(rest), rest), "text", rest, None)
    original = replace(original, pieces=(*original.pieces, tail))
    result = RestoredUnit(original.digest, "d" * 64, (RestoredSpan("text", "The cafe\u0301 was closed."),))
    assert prose_warnings(original, result) == (f"[R5-PROSE-COPY] {LOC}",)


def test_long_punctuation_and_sparse_prose_do_not_create_sentences():
    assert prose("Use the formula.", "Usar la " + "." * 10000 + "fórmula.") == ()


def test_only_one_notice_per_category_without_private_text():
    sentence = "The private sample was frozen."
    assert prose(sentence, " ".join([sentence] * 20)) == (
        f"[R5-PROSE-COPY] {LOC}", f"[R5-PROSE-REPEAT] {LOC}")


def review(source, response):
    from core.chunking.translation_quality import polarity_warnings

    prepared = protect_variables(unit(source))
    objective = prepare_objective(prepared)
    restored = restore_objective(objective, response, objective.digest)
    return numeric_warnings(prepared, restored) + polarity_warnings(prepared, restored)


_OPERATORS = (
    ("greater than", "mayor que"), ("less than", "menor que"),
    ("at least", "al menos"), ("at most", "como máximo"),
    ("equal to", "igual a"), ("not equal to", "distinto de"),
)


@pytest.mark.parametrize("anchor", "αβγδ")
@pytest.mark.parametrize("english,expected", _OPERATORS)
@pytest.mark.parametrize("other,spanish", _OPERATORS)
def test_operator_matrix(anchor, english, expected, other, spanish):
    warnings = review(f"{anchor} is {english} 0.05.", f"{{v0}} es {spanish} 0,05.")
    assert warnings == (() if expected == spanish else (f"[R5-NUM-RELATION] {LOC}",))


@pytest.mark.parametrize("source,target", [
    ("At least 30 observations were required.", "Se requerían como máximo 30 observaciones."),
    ("The sample contained fewer than 30 cases.", "La muestra contenía como máximo 30 casos."),
    ("The model required at most 50 mg.", "El modelo requirió al menos {v0}."),
    ("The estimate was less than 0.05.", "La estimación fue mayor que 0,05."),
    ("The value was greater than 20.", "El valor fue mayor o igual a 20."),
    ("α is greater than β.", "{v0} es menor que {v1}."),
    ("The value was at least 20.", "El valor fue > 20."),
    ("The limit was no more than 50.", "El límite fue al menos 50."),
    ("The value is not equal to 10.", "El valor es igual a 10."),
    ("The value was less than or equal to 70.", "El valor fue menor que 70."),
])
def test_grounded_bound_disagreement(source, target):
    assert review(source, target) == (f"[R5-NUM-RELATION] {LOC}",)


@pytest.mark.parametrize("source,target", [
    ("The sample contained at least 30 cases.", "La muestra contenía ≥ 30 casos."),
    ("The estimate was at most 0.05.", "La estimación fue ≤ 0,05."),
    ("The risk increased from 2% to 4%.", "El riesgo aumentó del 2 % al 4 %."),
    ("The sample contained at least 30 cases.", "La muestra contenía >= 30 casos."),
    ("The coefficient was not equal to 0.", "El coeficiente fue ≠ 0."),
    ("The value is equal to 30.", "El valor es = 30."),
    ("The estimate is less than or equal to 0.5.", "La estimación es <= 0,5."),
    ("The value is greater than or equal to 10.", "El valor no es menor que 10."),
    ("The value is not greater than 10.", "El valor no es mayor que 10."),
    ("The value is not equal to 10.", "El valor no es igual a 10."),
    ("α is at least 10.", "{v0} es como mínimo 10."),
    ("The loss was no more than 5%.", "La pérdida fue como máximo del 5%."),
    ("α is greater than β.", "{v0} es superior a {v1}."),
    ("At least 50% survived.", "Como máximo 50% murieron."),
    ("The probability of failure is less than 0.5.", "La probabilidad de éxito es mayor que 0,5."),
    ("The effect was not positive.", "El efecto fue negativo."),
    ("The effect was not negative.", "El efecto fue positivo."),
    ("The result was positive.", "El signo opuesto al del resultado fue negativo."),
    ("The result was not insignificant.", "El resultado fue significativo."),
    ("The first estimate is positive.", "La segunda estimación es negativa."),
    ("The test was negative.", "La prueba no fue positiva."),
    ("The effect may not be significant.", "El efecto podría ser significativo."),
    ("The sample is independent.", "La variable es dependiente."),
    ("If the test is positive, repeat it.", "Si la prueba es negativa, repítala."),
    ("It is false that the test was significant.", "La prueba no fue significativa."),
    ("The test was positive but the result was negative.", "La prueba fue negativa."),
    ("The sequence does not converge.", "La sucesión no converge."),
    ("There is no solution.", "No hay una solución."),
    ("No patient was excluded.", "Se incluyó a todos los pacientes."),
    ("Not all results were significant.", "Ningún resultado fue significativo."),
])
def test_equivalence_and_deliberate_abstention(source, target):
    assert review(source, target) == ()


@pytest.mark.parametrize("source,target", [
    ("The effect was not statistically significant.", "El efecto fue estadísticamente significativo."),
    ("The estimates were not significant.", "Las estimaciones fueron significativas."),
    ("The result was significant.", "El resultado no fue significativo."),
    ("The effect is not positive.", "El efecto es positivo."),
    ("The sample was not independent.", "La muestra fue independiente."),
    ("The sequence does not converge.", "La sucesión converge."),
    ("There is no solution.", "Hay una solución."),
    ("The limit exists.", "El límite no existe."),
    ("The null hypothesis was not rejected.", "La hipótesis nula fue rechazada."),
    ("α is not positive.", "{v0} es positivo."),
])
def test_predicate_negation(source, target):
    assert review(source, target) == (f"[R5-POLARITY-NEGATION] {LOC}",)


@pytest.mark.parametrize("source,target", [
    ("The test was positive.", "La prueba fue negativa."),
    ("The variables were independent.", "Las variables fueron dependientes."),
    ("The coefficient is negative.", "El coeficiente es positivo."),
])
def test_opposing_predicates(source, target):
    assert review(source, target) == (f"[R5-POLARITY-OPPOSITE] {LOC}",)


def test_relation_equivalence_cannot_clear_a_value_error():
    assert review("The value was at least 50.", "El valor fue ≥ 30.") == (f"[R5-NUM-VALUE] {LOC}",)


def test_continued_predicate_identity_and_location():
    from core.chunking.translation_quality import polarity_warnings

    other = "/pages/1/blocks/0"
    prepared = combine_continued_units((unit("The effect was not"), unit("significant.", other)))
    objective = prepare_objective(prepared)
    restored = restore_objective(objective, "El efecto fue significativo.", objective.digest)
    assert polarity_warnings(prepared, restored) == (f"[R5-POLARITY-NEGATION] {LOC}, {other}",)
    with pytest.raises(ValueError, match="identity mismatch"):
        polarity_warnings(prepared, replace(restored, unit_digest="0" * 64))


def test_opaque_formula_does_not_leak_into_relation_review():
    prepared = protect_variables(unit("We use α > β."))
    objective = prepare_objective(prepared)
    result = restore_objective(objective, "Usamos {v0}.", objective.digest)
    assert numeric_warnings(prepared, result) == ()


def test_two_math_occurrences_keep_original_order():
    prepared = protect_variables(unit("α is less than β."))
    objective = prepare_objective(prepared)
    with pytest.raises(ValueError, match="reordered"):
        restore_objective(objective, "{v1} es mayor que {v0}.", objective.digest)
