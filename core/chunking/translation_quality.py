"""Read-only translation checks on validated EN→ES units. No scientific admission."""
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
import re
import unicodedata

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
_RELATION = re.compile(r"(?:<=|>=|!=|<|>|≤|≥|±|≈|=|≠) *$")
_RANGE = re.compile(r" *(?:[-–]|to|a|al) *")
_SUPER = str.maketrans("⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "+-0123456789")
_SPACE = str.maketrans({"\u202f": " ", "\u00a0": " ", "−": "-", "μ": "µ"})


# Bounded comparison vocabulary, never supplied to the translation model.
_SYMBOLS = {"<=": "≤", ">=": "≥", "!=": "≠"}
_BOUNDS = {
    "≥": ("greater than or equal to", "greater or equal to", "no es menor que", "at least", "no less than", "not less than",
          "mayor o igual que", "mayor o igual a", "al menos", "como mínimo", "no menos de"),
    "≤": ("less than or equal to", "less or equal to", "no es mayor que", "at most", "no more than", "not greater than",
          "menor o igual que", "menor o igual a", "a lo sumo", "como máximo", "no más de"),
    ">": ("greater than", "more than", "higher than", "más de", "mayor que", "superior a"),
    "<": ("less than", "fewer than", "lower than", "menos de", "menor que", "inferior a"),
    "≠": ("not equal to", "different from", "distinto de", "distinta de", "diferente de", "no es igual a"),
    "=": ("equal to", "igual a"),
}
_WORD_OP = {phrase: op for op, phrases in _BOUNDS.items() for phrase in phrases}
_BOUND = re.compile(r"(?<!\w)(?:" + "|".join(sorted(_WORD_OP, key=len, reverse=True)) + r")$")
_COPULA = re.compile(r"(?:^| )(?:is|are|was|were|es|son|fue|fueron|era|eran|resultó|resultaron)$")
# A closed set of comparable subject heads. No inference across modifiers,
# subordinate clauses, complements, or different groups.
_HEADS = {
    "case": "case cases caso casos", "observation": "observation observations observación observaciones",
    "trial": "trial trials ensayo ensayos", "patient": "patient patients paciente pacientes",
    "effect": "effect effects efecto efectos", "result": "result results resultado resultados",
    "test": "test tests prueba pruebas", "estimate": "estimate estimates estimación estimaciones",
    "coefficient": "coefficient coefficients coeficiente coeficientes",
    "difference": "difference differences diferencia diferencias",
    "association": "association associations asociación asociaciones",
    "variable": "variable variables", "sample": "sample samples muestra muestras",
    "value": "value values valor valores", "solution": "solution solutions solución soluciones",
    "sequence": "sequence sequences sucesión sucesiones secuencia secuencias",
    "series": "series serie", "limit": "limit limits límite límites",
    "model": "model models modelo modelos", "mean": "mean means media medias",
    "variance": "variance variances varianza varianzas",
    "correlation": "correlation correlations correlación correlaciones",
    "hypothesis": "hypothesis hypotheses hipótesis",
    "distribution": "distribution distributions distribución distribuciones",
}
_HEAD = {word: key for key, words in _HEADS.items() for word in words.split()}


def _subject(text: str) -> str | None:
    text = re.sub(r"^(?:the|an?|el|la|los|las|un|una) ", "", text)
    if text == "\x00":  # one verified math occurrence, never a link or citation
        return text
    if text in ("null hypothesis", "hipótesis nula"):
        return "null"
    return _HEAD.get(text)


def _normal(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split()).removesuffix(".").rstrip()


_ACTION = re.compile(
    r"(?:(?P<head>.+) )?(?:(?P<require>requires?|required|requiere|requirió|requería)"
    r"|(?P<contain>contains?|contained|contiene|contenía))"
)


def _bound_subject(before: str, tail: str) -> str | None:
    # Match the subject and the counted noun, never a complementary outcome
    # (e.g. failure vs success). Allow an impersonal passive requirement.
    action = _ACTION.fullmatch(before)
    verb = ""
    if before in ("se requerían", "se requieren", "se requiere", "se requería"):
        before, verb = "", "require"
    elif action:
        before = action["head"] or ""
        verb = "require" if action["require"] else "contain"
    elif not before and tail.endswith((" were required", " was required")):
        verb = "require"
        tail = tail.rsplit(" ", 2)[0]
    subject = _subject(before) if before else ""
    counted = _HEAD.get(tail) if tail else ""
    if subject is None or counted is None:
        return None
    return f"{subject}:{verb}:{counted}"


def _bound(text: str) -> tuple[str, str | None] | None:
    """Single bound before a number or second anchor. Never interpret a formula."""
    text = " ".join(text.translate(_SPACE).split()).removesuffix(".").rstrip()
    match = _NUMBER.search(text)
    if match:
        suffix = _UNIT.match(text, match.end())
        tail = text[suffix.end() if suffix else match.end():].strip()
        prefix = text[:match.start()].strip()
    elif text.endswith("\x00") and text.count("\x00") == 2:
        prefix, tail = text[:-1].strip(), ""
    else:
        return None
    prefix, tail = _normal(prefix), _normal(tail)
    symbol = _RELATION.search(prefix)
    bound = symbol or _BOUND.search(prefix)
    if not bound:
        return None
    op = _SYMBOLS.get(bound[0], bound[0]) if symbol else _WORD_OP[bound[0]]
    before = _COPULA.sub("", prefix[:bound.start()].strip())
    if re.search(r"\b(?:not|no|never|nunca|ni|sin|neither|nor)\b", before):
        return None
    # Only a matched subject (or an isolated bound) permits a verbal inversion
    # warning. Equivalent words and symbols may also occur inside longer prose.
    subject = _bound_subject(before, tail)
    return op, subject


def _bound_change(source: str, target: str) -> bool | None:
    """Pair verbal and symbolic operators or compare a pair of math anchors."""
    left, right = _bound(source), _bound(target)
    if not left or not right:
        return None
    if left[0] == right[0]:
        return False
    if left[1] is not None and left[1] == right[1]:
        return True
    return None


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
        op = _SYMBOLS.get(op, op)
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
    if kind in ("text", "style_open", "style_close") or (kind == "literal" and text[:1].isdigit()):
        return text
    return " \x00 " if kind == "math" else "|"


def _differences(source: str, target: str) -> tuple[str, ...]:
    left, right = tuple(_quantities(source)), tuple(_quantities(target))
    bound = None
    if len(left) == len(right) == 1 or (not left and not right and source.count("\x00") == 2):
        bound = _bound_change(source, target)
    if left == right:
        return ("RELATION",) if bound else ()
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
        if bound is True or (bound is None and a.relation != b.relation):
            changes["RELATION"] = None
        if a.value != b.value or a.place != b.place or a.ambiguity != b.ambiguity:
            if a.ambiguity or b.ambiguity:
                changes["FORMAT"] = None
            elif a.value != b.value:
                changes["VALUE"] = None
            else:
                changes["PRECISION"] = None
    return tuple(changes)


def _location(unit: ProtectedUnit) -> str:
    return ", ".join(unit.members) if isinstance(unit, ContinuedUnit) else unit.block_locator


def _review_text(unit: ProtectedUnit, restored: RestoredUnit) -> tuple[str, str]:
    require(unit.digest == restored.unit_digest, "translation review identity mismatch")
    joins = frozenset(unit.joins) if isinstance(unit, ContinuedUnit) else frozenset()
    source = "".join((" " if i in joins else "") + _visible(p.kind, p.selection.adjudicated)
                     for i, p in enumerate(unit.pieces))
    target = "".join(_visible(s.kind, s.text) for s in restored.spans)
    return source, target


def numeric_warnings(unit: ProtectedUnit, restored: RestoredUnit) -> tuple[str, ...]:
    """Return bounded, ordered review notices, without quoting private prose."""
    source, target = _review_text(unit, restored)
    location = _location(unit)
    return tuple(f"[R5-NUM-{code}] {location}" for code in _differences(source, target))


# Review signals only. A protected occurrence occupies one opaque position.
# Identical surrounding prose with different values must not look like a loop.
_TOKEN = re.compile(r"\x00[0-9]+|\w+|(?<![.!?;])[.!?;]++(?=\s|$)")
_ABBREVIATIONS = frozenset("fig figs eq eqs ref refs dr mr ms prof al vs etc vol pp pág".split())
_EN_CUES = frozenset(
    "the this these those our their its which that with from into between without "
    "and or but of for in on to by them under through during than each".split()
)
_EN_CLAUSE = frozenset(
    "we they you it is are was were has have had been not can will should must would".split()
)


@dataclass(frozen=True, slots=True)
class _Prose:
    sentences: tuple[tuple[str, ...], ...]
    words: int


def _prose(parts: Iterator[tuple[str, str]], joins: frozenset[int] = frozenset()) -> _Prose:
    chunks: list[str] = []
    occurrence = 0
    for i, (kind, value) in enumerate(parts):
        if i in joins:
            chunks.append(" ")
        if kind in ("text", "style_open", "style_close"):
            chunks.append(value)
        else:
            chunks.append(f" \x00{occurrence} ")
            occurrence += 1
    text = unicodedata.normalize("NFC", "".join(chunks)).casefold()
    sentences: list[tuple[str, ...]] = []
    current: list[str] = []
    words = 0
    for match in _TOKEN.finditer(text):
        token = match[0]
        if token[0] in ".!?;":
            if not current:
                continue
            last = current[-1]
            if token == "." and (last in _ABBREVIATIONS or (len(last) == 1 and last.isalpha())):
                continue
            sentences.append(tuple(current))
            current.clear()
        else:
            current.append(token)
            words += int(token.isalpha())
    if current:
        sentences.append(tuple(current))
    return _Prose(tuple(sentences), words)


def _copied(source: _Prose, target: _Prose) -> bool:
    # Compare full sentences, including sentences embedded in translated prose.
    # A pair like "the" and "of" alone is weak evidence in a short name.
    originals = set(source.sentences)
    for sentence in target.sentences:
        if sentence not in originals:
            continue
        count = sum(w.isalpha() for w in sentence)
        clause = _EN_CLAUSE.intersection(sentence)
        cues = _EN_CUES.intersection(sentence)
        if count >= 4 and len(cues) + len(clause) >= 2 and (clause or count >= 8 or len(cues) >= 3):
            return True
    return False


def _repeats(prose: _Prose) -> tuple[int, int]:
    """Count duplicate sentence boundaries and short loops in linear time."""
    duplicates = loops = 0
    previous: tuple[str, ...] = ()
    for sentence in prose.sentences:
        if sentence == previous and sum(w.isalpha() for w in sentence) >= 2:
            duplicates += 1
        previous = sentence
        # Adjacent phrase copies, ignoring isolated doubled words. Require
        # four copies of one word, three of 2–4 words, two of 5–12 words.
        for width in range(1, min(12, len(sentence) // 2) + 1):
            copies = 4 if width == 1 else 3 if width < 5 else 2
            run = 0
            for i in range(width, len(sentence)):
                if sentence[i].isalpha() and sentence[i] == sentence[i - width]:
                    run += 1
                    if run == (copies - 1) * width:
                        loops += 1
                else:
                    run = 0
    return duplicates, loops


def _imbalance(longer: _Prose, shorter: _Prose) -> bool:
    # Conservative, symmetric review thresholds, not probabilities or proof.
    high, low = longer.words, shorter.words
    return ((high >= 4 and low == 0)
            or (high >= 12 and high >= 3 * low)
            or (high >= 5 and 3 * high >= 5 * low
                and len(longer.sentences) > len(shorter.sentences)))


def prose_warnings(unit: ProtectedUnit, restored: RestoredUnit) -> tuple[str, ...]:
    """Observe confirmed prose only. Never translate, edit or authorize replay."""
    require(unit.digest == restored.unit_digest, "prose review identity mismatch")
    joins = frozenset(unit.joins) if isinstance(unit, ContinuedUnit) else frozenset()
    source = _prose(((p.kind, p.selection.adjudicated) for p in unit.pieces), joins)
    target = _prose((s.kind, s.text) for s in restored.spans)
    codes: list[str] = []
    if (not any("*" in p.raw for p in unit.pieces)
            and any(s.kind == "text" and re.search(r"(?<!\*)\*{1,2}[^*\s][^*]*\*{1,2}(?!\*)", s.text)
                    for s in restored.spans)):
        codes.append("MARKUP")
    if _copied(source, target):
        codes.append("COPY")
    if any(b > a for a, b in zip(_repeats(source), _repeats(target), strict=True)):
        codes.append("REPEAT")
    if _imbalance(source, target):
        codes.append("POSSIBLE_OMISSION")
    elif _imbalance(target, source) and "REPEAT" not in codes:
        codes.append("POSSIBLE_ADDITION")
    location = _location(unit)
    return tuple(f"[R5-PROSE-{code}] {location}" for code in codes)


# Full-clause matches only. Negation of "positive" does not imply "negative".
_PREDICATES = {
    "significance": r"(?:statistically |estadísticamente )?(?:significant|significativ[oa]s?)",
    "positive": r"positive|positiv[oa]s?", "negative": r"negative|negativ[oa]s?",
    "independent": r"independent|independientes?", "dependent": r"dependent|dependientes?",
    "rejected": r"rejected|rechazad[oa]s?",
}
_PREDICATE = re.compile(
    r"(?P<head>.+?) (?P<negated>no )?(?:is|are|was|were|es|son|fue|fueron|era|eran|resultó|resultaron) "
    r"(?P<not>not )?(?:" + "|".join(f"(?P<{key}>{value})" for key, value in _PREDICATES.items()) + ")"
)
_VERB = re.compile(r"(?P<head>.+?) (?P<negated>does not |do not |did not |no )?"
                   r"(?:(?P<exist>exists?|existed|existen?|existió)|(?P<converge>converges?|converged|convergen?|convergió))")
_EXISTENCE = re.compile(
    r"(?:there (?:is|are|was|were) (?P<en>no )?|(?P<es>no )?(?:hay|existe|existen) )(?P<head>.+)"
)
_OPPOSITES = ({"positive", "negative"}, {"independent", "dependent"})


def _claim(text: str) -> tuple[str, str, bool] | None:
    text = _normal(text)
    # Restrict the recognition window, including the subject. Never search
    # for a matching subclause inside a conditional or reported assertion.
    if len(text) > 160:
        return None
    match = _PREDICATE.fullmatch(text)
    if match:
        head = _subject(match["head"])
        if not head or (match["negated"] and match["not"]):
            return None
        return head, str(match.lastgroup), bool(match["negated"] or match["not"])
    match = _VERB.fullmatch(text)
    if match and (head := _subject(match["head"])):
        return head, str(match.lastgroup), bool(match["negated"])
    match = _EXISTENCE.fullmatch(text)
    if match and (head := _subject(match["head"])):
        return head, "exist", bool(match["en"] or match["es"])
    return None


def polarity_warnings(unit: ProtectedUnit, restored: RestoredUnit) -> tuple[str, ...]:
    """Report conflicting assertions only for the same recognized subject."""
    source, target = _review_text(unit, restored)
    left, right = _claim(source), _claim(target)
    if not left or not right or left[0] != right[0]:
        return ()
    if left[1] == right[1] and left[2] != right[2]:
        code = "NEGATION"
    elif not left[2] and not right[2] and {left[1], right[1]} in _OPPOSITES:
        code = "OPPOSITE"
    else:
        return ()
    return (f"[R5-POLARITY-{code}] {_location(unit)}",)
