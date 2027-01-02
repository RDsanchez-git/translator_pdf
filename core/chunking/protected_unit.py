"""Focal preparation from admitted evidence and an explicit adjudicated selection.

This is not a document planner or a scientific admission mechanism.
"""
from collections.abc import Iterator
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import re
from typing import Literal
import unicodedata
from urllib.parse import urlsplit

from core.chunking import prose_math
from core.extraction.document_evidence import ExtractionEvidence, ObservedBlock


class ProtectedUnitError(ValueError):
    """Selection or protected content outside the supported contract."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ProtectedUnitError(f"[R5-UNIT-001] {reason}")


def validate_text(value: str, *, prose: bool) -> None:
    require(isinstance(value, str) and bool(value), "empty or invalid content")
    require(not any(unicodedata.category(c) in {"Cc", "Cf", "Cs"} or c == "\ufffd"
                    for c in value), "unsupported control or invalid character")
    require(not prose or ("{" not in value and "}" not in value), "reserved marker namespace")


def identity(value: object) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class SelectedPiece:
    locator: str
    start: int
    end: int
    adjudicated: str


PieceKind = Literal["text", "math", "link", "subscript", "superscript", "literal", "style_open", "style_close"]
TEXT_STYLES = frozenset(("bold", "italic", "emphasis", "underline"))
STYLE_BOUNDARIES = ("style_open", "style_close")
SCRIPT_STYLES = frozenset(("subscript", "superscript"))


def split_styles(styles: tuple[str, ...]) -> tuple[Literal["subscript", "superscript"] | None, frozenset[str]]:
    """An optional baseline shift is independent of text decorations."""
    names = frozenset(styles)
    decorations = names - SCRIPT_STYLES
    require(len(names) == len(styles) and not SCRIPT_STYLES <= names and decorations <= TEXT_STYLES,
            "unsupported style combination")
    if "subscript" in names:
        return "subscript", decorations
    if "superscript" in names:
        return "superscript", decorations
    return None, decorations


@dataclass(frozen=True, slots=True)
class UnitPiece:
    selection: SelectedPiece
    kind: PieceKind
    raw: str
    occurrence: int | None


@dataclass(frozen=True, slots=True)
class ProtectedUnit:
    source_sha256: str
    native_sha256: str
    reference_sha256: str
    block_locator: str
    pieces: tuple[UnitPiece, ...]

    @property
    def digest(self) -> str:
        return identity({"contract": "r5.protected-unit.v1", "languages": ["en", "es"],
                         **asdict(self)})


@dataclass(frozen=True, slots=True)
class ContinuedUnit(ProtectedUnit):
    """A single objective over explicitly related, unchanged source fragments."""
    members: tuple[str, ...]
    joins: tuple[int, ...]

    @property
    def digest(self) -> str:
        return identity({"contract": "r5.continued-unit.v1", "languages": ["en", "es"],
                         **asdict(self)})


def combine_continued_units(units: tuple[ProtectedUnit, ...]) -> ContinuedUnit:
    """Caller establishes the source relation; this only combines its pieces."""
    require(len(units) >= 2, "continued unit requires multiple fragments")
    first = units[0]
    members = tuple(u.block_locator for u in units)
    require(len(set(members)) == len(members), "duplicate continuation member")
    pieces: list[UnitPiece] = []
    joins: list[int] = []
    occurrence = 0
    for unit in units:
        require(type(unit) is ProtectedUnit and bool(unit.pieces)
                and (unit.source_sha256, unit.native_sha256, unit.reference_sha256)
                == (first.source_sha256, first.native_sha256, first.reference_sha256),
                "incompatible continuation fragment")
        if pieces:
            left = pieces[-1].raw.rstrip()
            right = unit.pieces[0].raw.lstrip()
            require(bool(left) and bool(right)
                    and all(unicodedata.category(ch) != "Pd" and ch not in "\u00ad\u2212"
                            for ch in (left[-1], right[0])), "ambiguous continuation boundary")
            joins.append(len(pieces))
        for piece in unit.pieces:
            require(piece.raw == piece.selection.adjudicated, "changed continuation literal")
            pieces.append(replace(piece, occurrence=occurrence) if piece.kind != "text" else piece)
            occurrence += int(piece.kind != "text")
    require(len({p.selection.locator for p in pieces}) == len(pieces), "duplicate continuation span")
    return ContinuedUnit(first.source_sha256, first.native_sha256, first.reference_sha256,
                         first.block_locator, tuple(pieces), members, tuple(joins))


@dataclass(frozen=True, slots=True)
class RestoredSpan:
    kind: PieceKind
    text: str
    locator: str | None = None
    occurrence: int | None = None


@dataclass(frozen=True, slots=True)
class RestoredUnit:
    unit_digest: str
    objective_digest: str
    spans: tuple[RestoredSpan, ...]
    scientific_admission: Literal["NOT_EVALUATED"] = "NOT_EVALUATED"


def prepare_unit(evidence: ExtractionEvidence, *, source_sha256: str, native_sha256: str,
                 reference_sha256: str, block_locator: str,
                 selection: tuple[SelectedPiece, ...]) -> ProtectedUnit:
    """Caller supplies admitted evidence and a separately verified adjudication.

    Character offsets refer to native Unicode strings. No normalization or
    semantic completeness inference is performed here.
    """
    require(all(re.fullmatch(r"[0-9a-f]{64}", value) is not None
                for value in (source_sha256, native_sha256, reference_sha256)), "invalid identity")
    require(source_sha256 == evidence.source.sha256 and native_sha256 == evidence.native.sha256,
            "source/native identity mismatch")
    blocks = tuple(block for block in evidence.blocks if block.locator == block_locator)
    require(len(blocks) == 1, "unknown or ambiguous block")
    block = blocks[0]
    require(block.role == "text" and not any(b.parent == block_locator for b in evidence.blocks)
            and block.literal is None and block.asset_path is None, "unsupported block")
    selected = {piece.locator for piece in selection}
    require(not any(span.locator in selected for other in evidence.blocks if other is not block
                    for span in other.spans), "ambiguous document span locator")
    return prepare_block_unit(block, source_sha256=source_sha256, native_sha256=native_sha256,
                              reference_sha256=reference_sha256, selection=selection,
                              require_math=True)


def prepare_block_unit(block: ObservedBlock, *, source_sha256: str, native_sha256: str,
                       reference_sha256: str, selection: tuple[SelectedPiece, ...],
                       require_math: bool, allow_literal_links: bool = False,
                       allow_literal_subscripts: bool = False, allow_inline_styles: bool = False,
                       protect_braces: bool = False) -> ProtectedUnit:
    """Shared transformation; caller validates document identity, role and leaf ownership."""
    require(bool(selection), "empty selection")
    locators = {span.locator: i for i, span in enumerate(block.spans)}
    require(len(locators) == len(block.spans), "ambiguous span locator")
    pieces: list[UnitPiece] = []
    previous: int | None = None
    occurrence = 0
    for i, piece in enumerate(selection):
        index = locators.get(piece.locator)
        if index is None:
            raise ProtectedUnitError("[R5-UNIT-001] unknown span locator")
        require(previous is None or index == previous + 1, "nonconsecutive selection")
        previous = index
        span = block.spans[index]
        script, decorations = split_styles(span.styles)
        if span.styles:
            require(span.kind == "text" and span.link_target is None and bool(span.text.strip())
                    and (script != "subscript" or allow_literal_subscripts)
                    and (allow_inline_styles or (script == "subscript" and not decorations)),
                    "unsupported style or link")
        require(span.link_target is None or allow_literal_links, "unsupported style or link")
        if span.kind not in ("text", "math"):
            raise ProtectedUnitError("[R5-UNIT-001] unsupported span kind")
        require(type(piece.start) is int and type(piece.end) is int
                and 0 <= piece.start < piece.end <= len(span.text), "invalid character range")
        require((i == 0 or piece.start == 0)
                and (i == len(selection) - 1 or piece.end == len(span.text)), "incomplete interval")
        raw = span.text[piece.start:piece.end]
        # Only exact documentary prose goes through protect_variables before dispatch.
        strict = span.kind == "text" and not (protect_braces and raw == piece.adjudicated
                                              and span.link_target is None and script is None)
        validate_text(raw, prose=strict)
        validate_text(piece.adjudicated, prose=strict)
        if script is not None:
            require(piece.start == 0 and piece.end == len(span.text)
                    and raw == piece.adjudicated and bool(raw.strip()), f"unsupported literal {script}")
            pieces.append(UnitPiece(piece, script, raw, occurrence))
            occurrence += 1
        elif span.link_target is not None:
            require(span.kind == "text" and piece.start == 0 and piece.end == len(span.text)
                    and raw == piece.adjudicated == span.link_target, "unsupported literal link")
            target = urlsplit(raw)
            require(target.scheme in ("http", "https") and bool(target.hostname)
                    and not any(ch.isspace() for ch in raw), "unsupported literal link")
            pieces.append(UnitPiece(piece, "link", raw, occurrence))
            occurrence += 1
        elif span.kind == "math":
            require(piece.start == 0 and piece.end == len(span.text)
                    and bool(raw.strip()) and bool(piece.adjudicated.strip()), "incomplete mathematics")
            pieces.append(UnitPiece(piece, "math", raw, occurrence))
            occurrence += 1
        else:
            pieces.append(UnitPiece(piece, "text", raw, None))
    require((not require_math or any(p.kind == "math" for p in pieces))
            and any(p.kind == "text" and p.selection.adjudicated.strip() for p in pieces),
            "mixed unit required" if require_math else "translated prose required")
    return ProtectedUnit(source_sha256, native_sha256, reference_sha256, block.locator, tuple(pieces))


# Closed alphabet for isolated variables, not a parser for words or formulae.
GREEK_VARIABLES = prose_math.GREEK_VARIABLES
# Recognize the mathematical blocks independently of the renderer's repertoire.
# Unmapped symbols reach the existing pre-translation admission check.
MATH_PATTERN = (
    "¬±×÷϶′‵ℂℊℋℌℍℎℏℐℑℒℓℕ℘ℙℚℛℜℝℤ℧ℨℬℭℯℰℱℲℳℴℵℶℷℸℼℽℾℿ⅀"
    "⌈⌉⌊⌋⌜⌝⌞⌟⌢⌣△▷▸▽▾◁◂◇◊◻◼♭♮♯"
    "\u2190-\u22ff\u27c0-\u27ff\u2900-\u2aff\U0001d400-\U0001d7ff"
)
_BOUNDARY = r"""\s.,;:!?()\[\]“”‘’"=+<>""" + MATH_PATTERN
ISOLATED_VARIABLE = re.compile(
    rf"(?<![^{_BOUNDARY}])[{GREEK_VARIABLES}](?![^{_BOUNDARY}])|[{MATH_PATTERN}]")


# Keep the script level separate from its compatibility decomposition.
SUPERSCRIPTS = "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁱⁿ"
SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥᵦᵧᵨᵩᵪ"
_SCRIPT = rf"[{SUPERSCRIPTS}{SUBSCRIPTS}]"
_BASE = rf"(?:[A-Za-z{GREEK_VARIABLES}ℝℕℚℂℤ∞]|[0-9]++(?:\.[0-9]++)?)"
# Only prose has decimal exponents. Native TeX keeps its single-token semantics.
_GROUP_EXP = r"\([−-]?(?:[A-Za-z]|[0-9]++)(?:[+−-][0-9]++)?\)"
PROSE_EXPONENT = re.compile(rf"\^([0-9]{{2,}}+|{_GROUP_EXP})")
_POWER = rf"\^(?:[0-9]++|[A-Za-z]|{_GROUP_EXP})"
_SUFFIX = rf"(?:{_SCRIPT}++|(?:_[A-Za-z0-9])?{_POWER})"
_ATOM = rf"{_BASE}(?:{_SUFFIX})?+(?![\w\u0300-\u036f])"
# A bare slash is ambiguous (A/B). Admit division after a mathematical anchor.
_DIVISION = rf"(?: *+/ *+[−-]?{_ATOM})*+"
_OPERATOR = r"(?: *+[=<>≤≥≠≈∈∉⊂⊆±×÷−+→⇒] *+| ++- ++)"
_EXPRESSION = (
    rf"{_ATOM}(?:{_OPERATOR}[−-]?{_ATOM}{_DIVISION})++|{_BASE}{_SUFFIX}{_DIVISION}"
)
# Never expose a mathematical continuation to translation after a shorter match.
_EDGE = rf"[\\^_/*=<>+{MATH_PATTERN}]"
_LEFT_EDGE = re.compile(rf"(?:{_EDGE}|[\w)/*^+-]\(|\w-|\d\.)\Z")
_PROSE_ASIDE = re.compile(r"\([a-z]{2,}\b(?!\()")
_RIGHT_EDGE = re.compile(rf"(?:{_EDGE}|\(|-(?=[A-Za-z0-9])|\.[0-9]|\) *+(?:{_EDGE}|\())")


def _check_boundary(text: str, match: re.Match[str]) -> None:
    if match.lastgroup:
        return
    start, end = match.span()
    left, right = start, end
    while left and text[left - 1] == " ":
        left -= 1
    while right < len(text) and text[right] == " ":
        right += 1
    adjacent_operand = (re.search(r"(?<!\w)[A-Za-z0-9]\Z", text[max(0, left - 2):left])
                        or re.match(r"[A-Za-z0-9](?!\w)", text[right:right + 2]))
    if len(match[0]) == 1 and match[0] not in GREEK_VARIABLES:
        # Adjacent catalog symbols already have their own protected occurrences.
        require(not re.search(r"[A-Za-z0-9_/*^]", text[start - 1:start] + text[end:end + 1]),
                "ambiguous mathematical symbol")
        if match[0] in "≤≥≠≈∈∉⊂⊆±×÷−→⇒":
            require(not adjacent_operand, "ambiguous mathematical relation")
        return
    require(not _LEFT_EDGE.search(text, max(0, left - 2), left)
            and (not _RIGHT_EDGE.match(text, right)
                 or right > end and _PROSE_ASIDE.match(text, right) is not None), "ambiguous mathematical boundary")
    if len(match[0]) > 1:
        # An adjacent standalone operand may be an implicit product.
        require(not adjacent_operand, "ambiguous implicit product")


_UNIT = r"(?:[kMGTcmnpu]?(?:mol|Hz|Pa|W|V|A|J|N|K|m|s|g))[²³]?"
_QUANTITY = rf"[0-9]++(?:\.[0-9]++)? +{_UNIT}(?:/{_UNIT})?"
PROTECTED_PROSE = re.compile(
    rf"(?<![\w\\\u0300-\u036f])(?:(?:{_EXPRESSION}|−[0-9]++(?:\.[0-9]++)?)|(?P<literal>{_QUANTITY}|{prose_math.IDENTIFIER})"
    rf")(?![\w\u0300-\u036f])|{ISOLATED_VARIABLE.pattern}")


# Keep label words translatable. Only explicit, bounded identifiers are literals.
_VISUAL_ID = r"[A-Z]?[0-9]++(?:\.[0-9]++)*+(?:[a-zA-Z]|\([a-zA-Z]\))?+"
_VISUAL_LABEL = (
    r"(?i:\b(?:(?P<figure>fig(?:ure|ura)?s?\.?)|(?P<table>tables?|tablas?|cuadros?|tabs?\.)"
    r"|(?P<chart>charts?|gráfic[oa]s?))\s+)"
)
_VISUAL_NUMBER = (
    rf"(?P<identifier>{_VISUAL_ID}(?:[-–]{_VISUAL_ID})?+)"
    r"(?![\w\u0300-\u036f]|\.[0-9]| *[=<>≤≥≠≈∈∉⊂⊆±×÷−+→⇒^])")
VISUAL_REFERENCE = re.compile(_VISUAL_LABEL + _VISUAL_NUMBER)
# Existing quantity and expression matches take precedence over label numbers.
_PROSE = re.compile(_VISUAL_LABEL + rf"(?!(?:{_QUANTITY}|{_EXPRESSION})(?!\w))"
                    + _VISUAL_NUMBER + r"|(?P<brace>[{}])|" + PROTECTED_PROSE.pattern)


def visual_key(match: re.Match[str]) -> tuple[str, str]:
    family = "figure" if match["figure"] else "table" if match["table"] else "chart"
    return family, match["identifier"]


def validate_style_ranges(spans: tuple[RestoredSpan, ...]) -> None:
    active = None
    visible = False
    for span in spans:
        if span.kind == "style_open":
            require(active is None and bool(span.locator) and not span.text, "invalid style opening")
            active = span.locator
            visible = False
        elif span.kind == "style_close":
            require(active is not None and active == span.locator and visible and not span.text,
                    "empty or mismatched style range")
            active = None
        elif span.text.strip():
            visible = True
    require(active is None, "unclosed style range")


def validate_visual_references(unit: ProtectedUnit, spans: tuple[RestoredSpan, ...]) -> None:
    """Compare explicit references in prose, never infer a target from its number."""
    joins = frozenset(unit.joins) if isinstance(unit, ContinuedUnit) else frozenset()
    source = "".join((" " if i in joins else "") + (p.raw if p.kind in ("text", "literal", *STYLE_BOUNDARIES) else "|")
                     for i, p in enumerate(unit.pieces))
    target = "".join(s.text if s.kind in ("text", "literal", *STYLE_BOUNDARIES) else "|" for s in spans)
    require([visual_key(m) for m in VISUAL_REFERENCE.finditer(source)]
            == [visual_key(m) for m in VISUAL_REFERENCE.finditer(target)],
            "visual reference mismatch")


def _intervals(text: str) -> Iterator[tuple[int, int, bool]]:
    """Reserve contextual literals before a suffix can start a math candidate."""
    cursor = 0
    for start, end in prose_math.contextual_literals(text):
        for left, right, literal in _unreserved(text[cursor:start]):
            yield cursor + left, cursor + right, literal
        yield start, end, True
        cursor = end
    for left, right, literal in _unreserved(text[cursor:]):
        yield cursor + left, cursor + right, literal


def _unreserved(text: str) -> Iterator[tuple[int, int, bool]]:
    """Merge structural candidates with existing literal and symbol recognition."""
    def simple(start: int, end: int) -> Iterator[tuple[int, int, bool]]:
        for match in _PROSE.finditer(text, start, end):
            _check_boundary(text, match)
            yield match.start("identifier") if match["identifier"] else match.start(), match.end(), bool(match.lastgroup)

    cursor = 0
    for left, right in prose_math.candidates(text):
        yield from simple(cursor, left)
        try:
            prose_math.parse(text[left:right])
        except ValueError as exc:
            raise ProtectedUnitError("[R5-UNIT-001] ambiguous mathematical expression") from exc
        yield left, right, False
        cursor = right
    yield from simple(cursor, len(text))


def protect_variables(unit: ProtectedUnit, styled: frozenset[str] = frozenset()) -> ProtectedUnit:
    """Split only exact prose after continuation checks. Retain source offsets."""
    joins = frozenset(unit.joins) if isinstance(unit, ContinuedUnit) else frozenset()
    boundaries: list[int] = []
    pieces: list[UnitPiece] = []
    occurrence = 0
    # Scan contiguous prose together so a split inside a word cannot create
    # a match. A single occurrence must have exactly one source locator.
    stop = offset = 0
    text = ""
    matches = _intervals(text)
    match = None
    for i, piece in enumerate(unit.pieces):
        if i in joins:
            boundaries.append(len(pieces))
        if piece.kind != "text":
            pieces.append(replace(piece, occurrence=occurrence))
            occurrence += 1
            continue
        if i >= stop:
            stop = i + 1
            while stop < len(unit.pieces) and stop not in joins and unit.pieces[stop].kind == "text":
                stop += 1
            text = "".join(p.raw for p in unit.pieces[i:stop])
            matches = _intervals(text)
            match = next(matches, None)
            offset = 0
        raw = piece.raw
        source = piece.selection
        # Zero-width anchors keep style metadata out of the model and the math scanner.
        if source.locator in styled:
            left = SelectedPiece(source.locator, source.start, source.start, "")
            pieces.append(UnitPiece(left, "style_open", "", occurrence))
            occurrence += 1
        start = 0
        while match is not None:
            pos = max(0, match[0] - offset)
            if pos >= len(raw):
                break
            end = match[1] - offset
            # A lexical prime may have its own font run. Preserve each source
            # slice separately without splitting mathematical expressions.
            crosses = end > len(raw)
            if crosses:
                require(match[2] and text.find("′", match[0], match[1]) >= 0, "ambiguous expression across spans")
                end = len(raw)
            if start < pos:
                require("^" not in raw[start:pos], "ambiguous mathematical exponent")
                pieces.append(_slice(piece, start, pos, None))
            protected = _slice(piece, pos, end, occurrence)
            pieces.append(replace(protected, kind="literal") if match[2] else protected)
            occurrence += 1
            start = end
            if crosses:
                break
            match = next(matches, None)
        offset += len(raw)
        if start < len(raw):
            require("^" not in raw[start:], "ambiguous mathematical exponent")
            pieces.append(_slice(piece, start, len(raw), None) if start else piece)
        if source.locator in styled:
            right = SelectedPiece(source.locator, source.end, source.end, "")
            pieces.append(UnitPiece(right, "style_close", "", occurrence))
            occurrence += 1
    require(any(p.kind == "text" and p.raw.strip() for p in pieces), "translated prose required")
    if isinstance(unit, ContinuedUnit):
        return replace(unit, pieces=tuple(pieces), joins=tuple(boundaries))
    return replace(unit, pieces=tuple(pieces))


def _slice(piece: UnitPiece, start: int, end: int, occurrence: int | None) -> UnitPiece:
    source = piece.selection
    require(piece.raw == source.adjudicated, "changed variable source")
    raw = piece.raw[start:end]
    selected = SelectedPiece(source.locator, source.start + start, source.start + end, raw)
    return UnitPiece(selected, "text" if occurrence is None else "math", raw, occurrence)


# A block is already a paragraph-sized objective. Only split overflowing
# objectives, never coalesce unrelated blocks or infer a new page boundary.
_BREAK = re.compile(r"(?:(?<=[.!?]) +(?=[A-Z0-9])|(?<=;) +(?=[A-Za-z]))")
_ABBR = re.compile(r"(?:\b[A-Za-z]|\b(?:e\.g|i\.e|et al|figs?|eqs?|refs?|dr|mr|mrs|prof|vs|no|vol|pp|sec|chap|etc))\.$", re.I)


def split_overflow(unit: ProtectedUnit) -> tuple[ProtectedUnit, ProtectedUnit]:
    """Prefer a balanced sentence cut, then a clause. Keep every source offset."""
    pieces = unit.pieces
    total = sum(len(p.selection.adjudicated) if p.kind == "text" else 1 for p in pieces)
    best: tuple[int, int, int, int] | None = None
    styled = False
    offset = 0
    depth = 0
    for i, piece in enumerate(pieces):
        if piece.kind in STYLE_BOUNDARIES:
            styled = piece.kind == "style_open"
        if piece.kind != "text":
            offset += 1
            continue
        text = piece.selection.adjudicated
        cursor = 0
        # A following text span may start the next sentence. Never cut a
        # cross-page join or a protected run just because a span ended.
        following = pieces[i+1] if i+1 < len(pieces) else None
        lookahead = (following.selection.adjudicated[:1] if following and following.kind == "text"
                     and not (isinstance(unit, ContinuedUnit) and i+1 in unit.joins) else "")
        for match in _BREAK.finditer(text + lookahead):
            end = match.end()
            for c in text[cursor:end]:
                depth += int(c in "([{") - int(c in ")]}")
            cursor = end
            if (styled or depth or text != piece.raw or _ABBR.search(text[max(0, match.start()-16):match.start()])
                    or text[max(0, match.start()-2):match.start()] == ".."):
                continue
            key = (int(text[match.start()-1] == ";"), abs(total-2*(offset+end)), i, end)
            if best is None or key < best:
                best = key
        for c in text[cursor:]:
            depth += int(c in "([{") - int(c in ")]}")
        offset += len(text)
    if best is None:
        raise ProtectedUnitError("[R5-UNIT-001] input budget exceeded without safe linguistic boundary")
    _, _, index, cut = best
    pivot = pieces[index]
    left = pieces[:index] + (_slice(pivot, 0, cut, None),)
    at_edge = cut == len(pivot.raw)
    right = pieces[index+1:] if at_edge else (_slice(pivot, cut, len(pivot.raw), None),) + pieces[index+1:]

    def segment(part: tuple[UnitPiece, ...], start: int) -> ProtectedUnit:
        numbers = iter(range(len(part)))
        local = tuple(p if p.kind == "text" else replace(p, occurrence=next(numbers)) for p in part)
        require(any(p.kind == "text" and any(c.isalpha() for c in p.raw) for p in local),
                "input budget split without prose")
        base = ProtectedUnit(unit.source_sha256, unit.native_sha256, unit.reference_sha256,
                             unit.block_locator, local)
        if isinstance(unit, ContinuedUnit):
            joins = tuple(j-start for j in unit.joins if start < j < start+len(part))
            first = sum(j <= start for j in unit.joins)
            if joins:
                return replace(unit, pieces=local, joins=joins, members=unit.members[first:first+len(joins)+1])
        return base

    return segment(left, 0), segment(right, index + int(at_edge))
