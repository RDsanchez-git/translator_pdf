"""Bounded recognition of untyped inline math. Offsets always refer to original prose."""
from functools import lru_cache
import re
import unicodedata
from collections.abc import Iterator

from lark import Lark, Tree, UnexpectedInput

GREEK_VARIABLES = "αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΥΦΨΩςϑϕϖϝϱϵϰ"
_FUNCTIONS = "sqrt|exp|log|ln|sin|cos|tan|lim|det|max|min"
_GRAMMAR = r"""
start: relation
relation: sum (REL sum)*
sum: product (ADD product)*
product: ADD? power (MUL ADD? power | power)*
power: atom scripts?
scripts: sub+ sup? | sup sub* | SCRIPT
sub: "_" (INDEX | arg)
INDEX.2: /[A-Za-z]{2,}+(?=[_^])/
sup: "^" arg
?arg: INT | VAR | group
?atom: INT | DEC | VAR | group | call | matrix | BIG | QUANT VAR
group: "(" relation ")"
call: FUNC "(" relation ("," relation)* ")"
matrix: "[" row (";" row)+ "]"
row: relation ("," relation)*
FUNC.3: /(?:FUNCTIONS|[a-zA-Z])(?=\()/
REL: /[=<>≤≥≠≈∈∉⊂⊆→⇒]/
ADD: /[+−±-]/
MUL: /[×÷\/·]/
BIG: /[∑∏∫∬∭∂∇]/
QUANT: /[∀∃]/
VAR: /[A-Za-zα-ωΑ-ΩGREEKℝℕℚℂℤ∞]/
SCRIPT: /[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ₀₁₂₃₄₅₆₇₈₉ᵢⱼ]+/
DEC.2: /[0-9]+\.[0-9]+/
INT: /[0-9]+/
%ignore / +/
""".replace("FUNCTIONS", _FUNCTIONS).replace("GREEK", GREEK_VARIABLES)


@lru_cache(maxsize=1)
def _parser() -> Lark:
    return Lark(_GRAMMAR, parser="lalr", propagate_positions=True)


def parse(value: str) -> Tree:
    if len(value) > 2048 or value.count("(") + value.count("[") > 64:
        raise ValueError("ambiguous mathematical complexity")
    if re.search(r"[_^][0-9]++(?:\.[0-9]|[A-Za-z])", value):
        raise ValueError("ambiguous mathematical script")
    try:
        tree = _parser().parse(value)
    except UnexpectedInput:
        raise ValueError("ambiguous mathematical expression") from None
    for scripts in tree.find_data("scripts"):
        if len(scripts.children) > 32:
            raise ValueError("ambiguous mathematical index chain")
    for matrix in tree.find_data("matrix"):
        widths = {len(row.children) for row in matrix.children if isinstance(row, Tree)}
        if len(widths) != 1 or max(widths) > 10:
            raise ValueError("ambiguous mathematical matrix")
    return tree


# Words, references and punctuation separate candidates. Separators inside
# arguments or matrices belong to the candidate. Slash alone is insufficient.
_LEX = re.compile(rf"(?:{_FUNCTIONS})(?=\()|[A-Za-z]+|[0-9]++(?:\.[0-9]++)?| +|.")
_SYMBOLS = GREEK_VARIABLES + "α-ωΑ-Ωℝℕℚℂℤ∞⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ₀₁₂₃₄₅₆₇₈₉ᵢⱼ=<>≤≥≠≈∈∉⊂⊆→⇒+±−×÷*/·∑∏∫∬∭∂∇∀∃()^_\\[\\],; -"
_ALLOWED = re.compile(rf"[{_SYMBOLS}]|[A-Za-z]|[0-9]+(?:\.[0-9]+)?|d[xy]|{_FUNCTIONS}")
_STRONG = re.compile(r"[∑∏∫∬∭∂∇∀∃]|[A-Za-z]\(|\[[^][;]*+;|[+^=≤≥<>/−×÷_]|[α-ωΑ-Ω]")
_COMPLEX = re.compile(r"[∑∏∫∬∭∂∇∀∃(^\[]|_[A-Za-z0-9]+ *[=≤≥+]|[=≤≥] *[A-Za-z]_")


# A Greek factor followed by a single Latin variable, optionally scripted.
# Keep ordinary words and Greek-language runs out of the implicit product.
_PRODUCT = re.compile(rf"[{GREEK_VARIABLES}][⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉ᵢⱼ]*+ *+[A-Za-z](?![A-Za-z])")
IDENTIFIER = r"[A-Za-z][A-Za-z0-9]*+(?:_[A-Za-z0-9]++)++"
_INDICES = re.compile(rf"(?<!\w)[A-Za-z{GREEK_VARIABLES}]_[A-Za-z0-9]+_[A-Za-z0-9]")


def structured(value: str) -> bool:
    return len(value) > 1 and bool((_COMPLEX.search(value) and _STRONG.search(value))
                                   or _PRODUCT.search(value) or _INDICES.search(value))


def candidates(text: str) -> Iterator[tuple[int, int]]:
    start = depth = 0
    for token in _LEX.finditer(text + "."):
        word = token[0]
        allowed = _ALLOWED.fullmatch(word) and (depth or word not in (",", ";"))
        if len(word) > 1 and word.isalpha() and word not in ("dx", "dy"):
            allowed = (text.startswith("(", token.end()) and bool(_ALLOWED.fullmatch(word))
                       or text[token.start() - 1:token.start()] == "_"
                       and text.startswith(("^", "_"), token.end()))
        if allowed:
            depth = max(0, depth + int(word in "([") - int(word in ")]"))
            continue
        raw = text[start:token.start()]
        value = raw.strip()
        left = start + len(raw) - len(raw.lstrip())
        start, depth = token.end(), 0
        if value.endswith(" (") and word.isalpha() and len(word) > 1:
            value = value[:-2].rstrip()
        if value.startswith(("a ", "A ", "I ")) and re.match(r" +[\w(]", value[1:]):
            trimmed = value[1:].lstrip()
            left += len(value) - len(trimmed)
            value = trimmed
        # An English article before a prose word is not a factor.
        if len(word) > 1 and word.isalpha() and raw.endswith(" ") and value.endswith(" a"):
            value = value[:-2].rstrip()
        if unicodedata.combining(word[0]):
            continue
        # Underscores alone do not distinguish tensor indices from field names.
        # Leave bare identifiers to the literal matcher, including in parentheses.
        if re.fullmatch(rf"{IDENTIFIER}(?: *, *{IDENTIFIER})*+", value.strip("() ")):
            continue
        if not structured(value):
            continue
        if re.fullmatch(r"\([A-Za-zα-ωΑ-Ω0-9]+(?:/[A-Za-z0-9]+)?\)", value):
            continue
        if not re.search(rf"[A-Za-z0-9{GREEK_VARIABLES}]", value):
            continue
        if value.startswith("/") or value.endswith("-") and word.isalpha():
            continue
        yield left, left + len(value)
