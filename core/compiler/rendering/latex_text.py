"""Direct composition of a focal restored paragraph; not a general TeX parser."""
import re

from core.chunking.protected_unit import ProtectedUnit, RestoredUnit, require, validate_text


class LatexEscaper:
    """
    Escapado de caracteres reservados de LaTeX.

    NADR-06 §5.2 R1-R3: Este componente opera exclusivamente sobre texto
    prosa ya saneado de regiones matemáticas. La protección de sintaxis
    matemática es responsabilidad del caller (TextRenderStrategy).

    No aplicar directamente sobre texto que pueda contener LaTeX legítimo.
    """
    _ESCAPE_MAP = {
        '\\': r'\textbackslash{}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
        '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}'
    }
    _TRANSLATION_TABLE = str.maketrans(_ESCAPE_MAP)

    @classmethod
    def escape(cls, text: str) -> str:
        if not text:
            return ""
        return text.translate(cls._TRANSLATION_TABLE)


# Only the accredited inline blackboard-bold letter with integer exponent.
# No arbitrary commands, comments, groups or active TeX from native extraction.
_MATH = re.compile(r"\\mathbb *\{ *[A-Z] *\} *\^ *\{ *[0-9]{1,4} *\}")


def render_restored_paragraph(restored: RestoredUnit, unit: ProtectedUnit,
                              expected_objective_digest: str) -> str:
    """Caller supplies a confirmed, separately admitted unit and objective.
    
    This is composition, not scientific admission or receipt verification.
    """
    require(restored.unit_digest == unit.digest
            and restored.objective_digest == expected_objective_digest
            and re.fullmatch(r"[0-9a-f]{64}", expected_objective_digest) is not None,
            "render identity mismatch")
    require(not any(piece.kind == "link" for piece in unit.pieces), "unsupported focal link")
    require(not any(piece.kind == "subscript" for piece in unit.pieces), "unsupported focal subscript")
    require(not any(piece.kind == "literal" for piece in unit.pieces), "unsupported focal literal")
    math = tuple(piece for piece in unit.pieces if piece.kind == "math")
    require(len(math) == 1 and math[0].occurrence == 0, "render requires one protected occurrence")
    protected = math[0]
    require(_MATH.fullmatch(protected.selection.adjudicated) is not None,
            "unsupported focal mathematics")
    fragments: list[str] = []
    occurrences = 0
    prose = False
    for span in restored.spans:
        if span.kind == "text":
            require(span.locator is None and span.occurrence is None, "unexpected prose provenance")
            validate_text(span.text, prose=True)
            prose = prose or bool(span.text.strip())
            fragments.append(LatexEscaper.escape(span.text))
        elif span.kind == "math":
            require(span.locator == protected.selection.locator
                    and type(span.occurrence) is int and span.occurrence == protected.occurrence
                    and span.text == protected.selection.adjudicated, "protected math mismatch")
            occurrences += 1
            fragments.append(r"\(" + span.text + r"\)")
        else:
            raise ValueError("unsupported restored span kind")
    require(occurrences == 1 and prose, "incomplete restored paragraph")
    return "".join(fragments)
