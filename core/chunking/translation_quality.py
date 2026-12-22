"""Read-only numeric checks on validated EN→ES units. No scientific admission."""
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
import re

from core.chunking.protected_unit import ContinuedUnit, ProtectedUnit, RestoredUnit, require

# Match whole candidate runs before interpreting separators. Never strip grouping
# blindly. Only group spaces followed by a triplet, not arbitrary adjacent values.
_NUMBER = re.compile(
    r"(?<!\w)(?P<sign>[+-] *+)?"
    r"(?P<body>[0-9]++(?:[.,][0-9]++| [0-9]{3}(?![0-9]))*+|[.,][0-9]++)"
    r"(?:(?:[eE]| *[×·] *10 *\^ *)(?P<exponent>[+-]?[0-9]++)"
    r"| *[×·] *10(?P<super>[⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]++))?"
)
# Case-sensitive symbols only. Unknown words are not inferred to be units.
_SYMBOL = (r"(?:[qryzafpnuµμmcdhkMGTPEZYRQ]?(?:mol|Hz|Pa|W|V|A|J|N|K|m|s|g|L|l|"
           r"rad|cd|C|F|H|S|T|Bq|Gy|Sv|eV|Ω)|min|h|°[CF]|°)(?:[²³])?")
_UNIT = re.compile(r" *(?P<unit>%|‰|(?:[Pp]or ciento|[Pp]ercent)\b|"
                   + _SYMBOL + r"(?:/" + _SYMBOL + r")?(?!\w))")
_GROUPED = re.compile(r"[1-9][0-9]{0,2}(?P<sep>[., ])[0-9]{3}(?:(?P=sep)[0-9]{3})*")
_RELATION = re.compile(r"(?:<=|>=|<|>|≤|≥|±|≈) *$")
_RANGE = re.compile(r" *(?:[-–]|to|a) *")
_SUPER = str.maketrans("⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "+-0123456789")
_SPACE = str.maketrans({"\u202f": " ", "\u00a0": " ", "−": "-", "μ": "µ"})


@dataclass(frozen=True, slots=True)
class _Quantity:
    value: Decimal
    sign: str
    unit: str
    relation: str
    place: int
    ambiguity: str


def _decimal(body: str) -> tuple[str, bool] | None:
    """Return validated decimal spelling and whether grouping is ambiguous."""
    if len(body) > 128:
        return None
    if body.isdigit():
        return body, len(body) > 1 and body.startswith("0")
    if _GROUPED.fullmatch(body):
        sep = next(c for c in body if not c.isdigit())
        if sep == " " or body.count(sep) > 1:
            return body.replace(sep, ""), False
        # A single separator with three trailing digits could be decimal.
        return body.replace(",", "."), True
    i = max(body.rfind("."), body.rfind(","))
    if i < 0 or not body[i + 1:].isdigit():
        return None
    whole = body[:i]
    if whole and not whole.isdigit():
        group = _GROUPED.fullmatch(whole)
        if not group or group["sep"] == body[i]:
            return None
        whole = whole.replace(group["sep"], "")
    return (whole or "0") + "." + body[i + 1:], False


def _quantities(text: str) -> Iterator[_Quantity | str]:
    text = text.translate(_SPACE)
    end = 0
    for match in _NUMBER.finditer(text):
        start = match.start("body")
        if start < end:
            continue
        sign = (match["sign"] or "").strip()
        gap = text[end:start]
        relation = _RELATION.search(gap.rstrip("+- "))
        op = relation[0].strip() if relation else ""
        if end and _RANGE.fullmatch(gap):
            sign, op = "", "range"
        elif end and sign and _RANGE.fullmatch(text[end:match.start()]):
            op = "range"
        parsed = _decimal(match["body"])
        exponent = match["exponent"] or (match["super"] or "0").translate(_SUPER)
        suffix = _UNIT.match(text, match.end())
        end = suffix.end() if suffix else match.end()
        unit = suffix["unit"] if suffix else ""
        if unit.lower() in ("percent", "por ciento"):
            unit = "%"
        if parsed is None or len(exponent) > 6:
            # Preserve an opaque spelling for unchanged section/version numbers.
            yield text[match.start():end]
            continue
        digits, ambiguous = parsed
        value = Decimal(digits + "e" + exponent)
        place = int(exponent) - len(digits.partition(".")[2])
        yield _Quantity(value, sign, unit, op, place, match["body"] if ambiguous else "")


def _visible(kind: str, text: str) -> str:
    # Include literal quantities together with their external sign. Keep opaque
    # anchors as boundaries so adjacent prose cannot fuse across a formula.
    if kind == "text" or (kind == "literal" and text[:1].isdigit()):
        return text
    return "|"


def _differences(source: str, target: str) -> tuple[str, ...]:
    left, right = tuple(_quantities(source)), tuple(_quantities(target))
    if left == right:
        return ()
    if len(left) != len(right):
        return ("COUNT",)
    if Counter(left) == Counter(right):
        return ("ORDER",)
    changes: dict[str, None] = {}
    for a, b in zip(left, right, strict=True):
        if a == b:
            continue
        if isinstance(a, str) or isinstance(b, str):
            changes["FORMAT"] = None
            continue
        if a.sign != b.sign:
            changes["SIGN"] = None
        if a.unit != b.unit:
            changes["UNIT"] = None
        if a.relation != b.relation:
            changes["RELATION"] = None
        if a.value != b.value or a.place != b.place or a.ambiguity != b.ambiguity:
            if a.ambiguity or b.ambiguity:
                changes["FORMAT"] = None
            elif a.value != b.value:
                changes["VALUE"] = None
            else:
                changes["PRECISION"] = None
    return tuple(changes)


def numeric_warnings(unit: ProtectedUnit, restored: RestoredUnit) -> tuple[str, ...]:
    """Return bounded, ordered review notices, without quoting private prose."""
    require(unit.digest == restored.unit_digest, "numeric review identity mismatch")
    joins = frozenset(unit.joins) if isinstance(unit, ContinuedUnit) else frozenset()
    source = "".join((" " if i in joins else "") + _visible(p.kind, p.selection.adjudicated)
                     for i, p in enumerate(unit.pieces))
    target = "".join(_visible(s.kind, s.text) for s in restored.spans)
    location = ", ".join(unit.members) if isinstance(unit, ContinuedUnit) else unit.block_locator
    return tuple(f"[R5-NUM-{code}] {location}" for code in _differences(source, target))
