"""Document preparation over admitted evidence, without scientific adjudication or I/O."""
from collections.abc import Iterator
from dataclasses import asdict, dataclass, replace
import re
from typing import Literal

from core.chunking.protected_unit import (
    ProtectedUnit, ProtectedUnitError, SelectedPiece, combine_continued_units, identity, prepare_block_unit, protect_variables, require,
    SCRIPT_STYLES, VISUAL_REFERENCE, visual_key,
)
from core.extraction.document_evidence import ExtractionEvidence, ObservedBlock, ObservedSpan

BlockAction = Literal["translate", "preserve", "group", "unresolved", "continue"]
_ACTIONS = frozenset(("translate", "preserve", "group", "unresolved", "continue"))
_LINGUISTIC = frozenset(("text", "document_title", "heading",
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


_MARGIN = {"header", "footer", "footnote", "page_number"}


def _edge(blocks: tuple[ObservedBlock, ...], page: list[int], index: int, *,
          end: bool, columns: bool) -> bool:
    """Require an exposed edge in this lane and corroborate ambiguous widths."""
    box = blocks[index].bbox
    if not box:
        return False
    left, top, right, bottom = box
    aligned = False
    ambiguous = columns
    for i in page:
        if i == index:
            continue
        other = blocks[i]
        if not other.bbox:
            return False
        x, y, r, b = other.bbox
        if r <= left or x >= right:
            if other.role == "text":
                ambiguous = True
                if not columns and (x >= right if end else r <= left):
                    return False
            continue
        if other.role in _MARGIN:
            if ((b > top and y < bottom) or (other.role == "header" and b > top)
                    or (other.role in ("footnote", "footer") and y < bottom)):
                return False
            continue
        if (b > top if end else y < bottom):
            return False
        # Tolerate small indentation relative to the observed paragraph width.
        tolerance = (right - left) / 10
        if other.role == "text" and abs(x-left) <= tolerance and abs(r-right) <= tolerance:
            aligned = True
        if x < left - tolerance or r > right + tolerance:
            ambiguous = True
    return aligned or not ambiguous


def _column_peer(block: ObservedBlock, peers: list[ObservedBlock]) -> bool:
    if not block.bbox:
        return False
    x, _, right, _ = block.bbox
    return any(p.role == "text" and p is not block and p.bbox
               and abs(p.bbox[0]-x) <= .04 and p.bbox[2] >= right-.04 for p in peers)


def section_gap(blocks: tuple[ObservedBlock, ...], j: int, i: int) -> float | None:
    """Upper edge of the empty band preceding a new two-column section."""
    if j < 2 or i != j + 1:
        return None
    title, head, tail = blocks[j-1], blocks[j], blocks[i]
    a, b, t = head.bbox, tail.bbox, title.bbox
    if (not a or not b or not t or not head.page_number == title.page_number == tail.page_number
            or title.role != "heading" or title.parent or title.reported_continuation
            or not title.spans or any(s.kind != "text" for s in title.spans)
            or not (a[0] <= t[0] < t[2] <= a[2] <= b[0] and t[1] <= b[1] < t[3] <= a[1])):
        return None
    prior = blocks[j-2]
    if (prior.page_number != tail.page_number or prior.role != "text" or not prior.bbox
            or prior.bbox[0] > b[0] or prior.bbox[2] < b[2] or prior.bbox[3] >= t[1]):
        return None
    return prior.bbox[3]


def column_breaks(blocks: tuple[ObservedBlock, ...]) -> dict[int, int]:
    """Reported cuts with independently established columns. Never cross other prose."""
    pages: dict[int, list[ObservedBlock]] = {}
    for b in blocks:
        pages.setdefault(b.page_number, []).append(b)
    result: dict[int, int] = {}
    previous = -1
    for i, tail in enumerate(blocks):
        if tail.role in _MARGIN or tail.role in ("figure", "chart", "table", "visual_body", "caption"):
            continue
        j, previous = previous, i
        if j < 0 or tail.role != "text" or not tail.reported_continuation:
            continue
        head = blocks[j]
        a, b = head.bbox, tail.bbox
        if (not a or not b or head.role != "text" or head.parent or tail.parent
                or "/content/" in head.locator or "/content/" in tail.locator
                or not head.spans or head.spans[-1].kind != "text" or not tail.spans
                or not re.search(r"[A-Za-z,.!?—]$", head.spans[-1].text.rstrip())
                or not (tail.spans[0].kind == "math" or tail.spans[0].text.lstrip()[:1].isalpha())):
            continue
        same = head.page_number == tail.page_number
        if not (a[2] <= b[0] and a[1] > b[1] if same else
                head.page_number+1 == tail.page_number and b[2] <= a[0]):
            continue
        left, right = pages[head.page_number], pages[tail.page_number]
        if not (_column_peer(head, left) and _column_peer(tail, right)):
            continue
        if any(not c.bbox or (c.bbox[0] < a[2] and a[0] < c.bbox[2] and c.bbox[3] > a[3])
               for c in left if c.role not in _MARGIN):
            continue
        band = section_gap(blocks, j, i)
        earlier: set[str] = set()
        if band is not None:
            for c in right:
                if c is blocks[j-1]:
                    break
                earlier.add(c.locator)
            if not _column_peer(tail, [c for c in right if c.bbox and c.bbox[1] >= b[3]]):
                continue
        if any(not c.bbox or (c.bbox[0] < b[2] and b[0] < c.bbox[2] and c.bbox[1] < b[1]
                                  and (band is None or c.bbox[3] > band or c.locator not in earlier)
                                  and not (same and c.role in ("figure", "chart", "table", "visual_body", "caption")
                                           and c.bbox[3] <= b[1]))
               for c in right if c.role not in _MARGIN and c not in blocks[j+1:i]):
            continue
        if any(not c.bbox or c.page_number != tail.page_number or c.bbox[3] > b[1]
               for c in blocks[j+1:i] if c.role not in _MARGIN):
            continue
        result[i] = j
    return result


def _separate_fragment(blocks: tuple[ObservedBlock, ...], j: int, i: int) -> bool:
    # Never pull prose across an intervening object or discard punctuation.
    tail = blocks[i].bbox
    return (any(c.role not in _MARGIN and c.bbox and tail and c.bbox[3] <= tail[1]
                for c in blocks[j+1:i])
            or blocks[j].spans[-1].text.rstrip().endswith((".", "!", "?", "—")))


def page_boundaries(blocks: tuple[ObservedBlock, ...]) -> dict[int, int]:
    """Native reading order proposes pairs. Geometry can veto, never reorder."""
    pages: dict[int, list[int]] = {}
    for i, block in enumerate(blocks):
        pages.setdefault(block.page_number, []).append(i)
    pairs: dict[int, int] = {}
    previous = -1
    for top, tail in enumerate(blocks):
        if tail.role in _MARGIN:
            continue
        j, previous = previous, top
        if not (tail.role == "text" and tail.reported_continuation or tail.role == "caption"):
            continue
        current = pages[tail.page_number]
        entries = [i for i in current if blocks[i].role not in _MARGIN]
        # MinerU can emit a complete visual group before physically earlier prose.
        if top != entries[0] and all(blocks[i].role in (
                "figure", "chart", "table", "visual_body", "caption") for i in entries if i < top):
            j = next((i for i in reversed(pages.get(tail.page_number - 1, []))
                      if blocks[i].role not in _MARGIN), -1)
        if j < 0:
            continue
        head = blocks[j]
        a, b = head.bbox, tail.bbox
        same = head.page_number == tail.page_number
        if (head.page_number not in (tail.page_number, tail.page_number - 1)
                or head.role != "text" or head.parent or "/content/" in head.locator or not a or not b
                or not head.spans or head.spans[-1].kind != "text"
                or not head.spans[-1].text.rstrip()[-1:].isalpha()
                or not tail.spans or tail.spans[0].kind != "text"
                or not tail.spans[0].text.lstrip()[:1].islower()):
            continue
        if same and (a[2] > b[0] or a[1] <= b[1] or tail.role != "text"
                     or any(c.bbox and a[2] <= c.bbox[0] and c.bbox[2] <= b[0]
                            and c.role not in _MARGIN for c in (blocks[k] for k in current))):
            continue
        if not (_edge(blocks, pages[head.page_number], j, end=True, columns=same)
                and _edge(blocks, current, top, end=False, columns=same)):
            continue
        if tail.role == "text":
            if tail.parent or "/content/" in tail.locator:
                continue
        elif tail.role == "caption" and tail.parent == blocks[entries[0]].locator:
            # Require an independently labelled caption below the body and
            # an unfinished grammatical dependency across the page break.
            group = blocks[entries[0]]
            children = [blocks[i] for i in entries if blocks[i].parent == group.locator]
            if (tail.reported_continuation is False or group.role not in ("table", "chart", "figure")
                    or not group.bbox or top != entries[0] + 1
                    or [c.role for c in children] != ["caption", "visual_body", "caption"]
                    or not children[2].bbox or children[2].bbox[1] < group.bbox[3]
                    or not re.search(r"\b(?:requires?|includes?|involves?|using|with|and|of|for|to|the|a|an)$",
                                     head.spans[-1].text.rstrip(), re.I)):
                continue
            label = VISUAL_REFERENCE.match("".join(s.text for s in children[2].spans).lstrip())
            if not label or (visual_key(label)[0] == "table") != (group.role == "table"):
                continue
            if VISUAL_REFERENCE.match(tail.spans[0].text.lstrip()) or not re.search(
                    r"[.!?]$", tail.spans[-1].text.rstrip()):
                continue
        else:
            continue
        pairs[top] = j
    return pairs


def boundary_pin(source_sha256: str, head: ObservedBlock, tail: ObservedBlock) -> str:
    return identity([source_sha256, asdict(head), asdict(tail)])


def _confirmed(evidence: ExtractionEvidence, candidates: dict[int, int]) -> dict[int, int]:
    candidates = {**column_breaks(evidence.blocks), **candidates}
    pins = set(evidence.pdf_boundaries)
    pairs = {i: j for i, j in candidates.items()
             if boundary_pin(evidence.source.sha256, evidence.blocks[j], evidence.blocks[i]) in pins}
    require(len(pairs) == len(evidence.pdf_boundaries), "invalid PDF boundary evidence")
    return pairs


def note_groups(blocks: tuple[ObservedBlock, ...]) -> tuple[dict[int, tuple[int, ...]], tuple[str, ...]]:
    """Only reorder a contiguous note band with unique, numbered column owners."""
    groups: dict[int, tuple[int, ...]] = {}
    warnings: list[str] = []
    start = 0
    while start < len(blocks):
        page = blocks[start].page_number
        end = start
        while end < len(blocks) and blocks[end].page_number == page:
            end += 1
        band = end
        while band > start and blocks[band-1].role in ("page_number", "footer"):
            band -= 1
        finish = band
        while band > start and not blocks[band-1].parent and blocks[band-1].role in ("footnote", "equation"):
            band -= 1
        start = end
        notes = [i for i in range(band, finish) if blocks[i].role == "footnote"]
        if not notes:
            continue
        labels = {i: int(m[1]) for i in notes
                  if (m := re.match(r"^\s*(\d{1,6})[.)]\s", "".join(s.text for s in blocks[i].spans)))}
        boxes = {i: b for i in range(band, finish) if (b := blocks[i].bbox)}
        if (not labels or len(set(labels.values())) != len(labels) or len(boxes) != finish-band):
            if len(notes) > 1 or finish-band > len(notes):
                warnings.append(f"Revisar asociación de notas en página {page}")
            continue
        # A preceding body equation above every anchor is outside the band.
        top = min(boxes[i][1] for i in labels)
        while band < finish and blocks[band].role == "equation" and boxes[band][3] < top:
            band += 1
        runs = {i: [i] for i in labels}
        for i in range(band, finish):
            if i in labels:
                continue
            x, y, r, bottom = boxes[i]
            owners = [j for j in labels if boxes[j][0] <= (x+r)/2 <= boxes[j][2]
                      and boxes[j][1] < y and boxes[j][3] < bottom]
            if len(owners) != 1:
                break
            runs[owners[0]].append(i)
        else:
            ordered = sorted(labels, key=labels.__getitem__)
            flat = tuple(i for j in ordered for i in sorted(runs[j], key=lambda k: boxes[k][1]))
            # An isolated trailing display might be body content. Require a closing fragment.
            if (all(blocks[max(v, key=lambda k: boxes[k][1])].role == "footnote" for v in runs.values())
                    and set(flat) == set(range(band, finish))):
                groups[band] = flat
                continue
        warnings.append(f"Revisar asociación de notas en página {page}")
    return groups, tuple(warnings)


def running_margins(evidence: ExtractionEvidence) -> set[str]:
    """Keep the original blocks for hierarchy, coverage and replay."""
    if evidence.editorial is None:
        return set()
    titles: set[str] = set()
    bounds: dict[int, tuple[float, float]] = {}
    for b in evidence.blocks:
        if b.role == "text" and b.bbox:
            top, bottom = bounds.get(b.page_number, (1., 0.))
            bounds[b.page_number] = min(top, b.bbox[1]), max(bottom, b.bbox[3])
    repeats: dict[tuple[str, str], set[int]] = {}
    candidates: dict[str, tuple[str, str]] = {}
    for b in evidence.blocks:
        if (b.parent or not b.spans or b.literal is not None or b.asset_path or b.reported_continuation
                or any(s.kind != "text" or s.link_target for s in b.spans)):
            continue
        label = " ".join("".join(s.text for s in b.spans).casefold().split())
        if not label:
            continue
        if b.role in ("document_title", "heading"):
            titles.add(label)
        elif b.role in ("header", "footer") and b.bbox:
            # Never suppress footnotes or infer margins from a fixed page percentage.
            top, bottom = bounds.get(b.page_number, (1., 0.))
            if (b.role == "header" and b.bbox[3] > top) or (b.role == "footer" and b.bbox[1] < bottom):
                continue
            key = b.role, label
            repeats.setdefault(key, set()).add(b.page_number)
            candidates[b.locator] = key
    # Repetition does not establish semantic redundancy. Preserve the first
    # occurrence for display unless the header is already a real title.
    redundant = {key for key in repeats if key[0] == "header" and
                 (key[1] in titles or re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", key[1]) in titles)}
    retained: set[tuple[str, str]] = set()
    suppressed: set[str] = set()
    for loc, key in candidates.items():
        if key in redundant:
            suppressed.add(loc)
        elif len(repeats[key]) > 1:
            if key in retained:
                suppressed.add(loc)
            else:
                retained.add(key)
    return suppressed


def run_in_candidates(
    blocks: tuple[ObservedBlock, ...],
) -> Iterator[tuple[ObservedBlock, ObservedBlock, ObservedBlock]]:
    """Propose a trailing paragraph only. A shared caption can also span several panels."""
    peers: list[ObservedBlock] = []
    for i, b in enumerate(blocks):
        if i and blocks[i-1].page_number != b.page_number:
            peers.clear()
        if (b.role not in ("text", "caption") or not b.bbox or not b.spans
                or b.reported_anchor or b.reported_continuation or b.spans[0].kind != "text"
                or not RUN_IN.match(b.spans[0].text, 0, 128)):
            continue
        if b.role == "text" and b.parent is None:
            peers = [*peers[-1:], b]
            continue
        if (b.role != "caption" or i < 2 or len(peers) != 2
                or i+1 < len(blocks) and blocks[i+1].parent == b.parent):
            continue
        group, body = blocks[i-2:i]
        if (group.role not in _GROUPS or group.locator != b.parent or body.parent != b.parent
                or body.role != "visual_body" or not body.bbox):
            continue
        left, top, right, _ = b.bbox
        x, body_top, end, bottom = body.bbox
        # Normalized edges tolerate 2% detector jitter. Reject same-column captions.
        if (top <= bottom or right - left < 1.5 * (end - x) or left > x + .02 or right < end - .02):
            continue
        if all(p.bbox and p.bbox[3] <= body_top and abs(p.bbox[0]-left) <= .02
               and abs(p.bbox[2]-right) <= .02 for p in peers):
            yield b, peers[0], peers[1]


# A short alphabetic run-in heading, then prose. Exclude labels and panel identifiers.
RUN_IN = re.compile(r"(?!(?i:fig(?:ure)?|table|chart|algorithm|listing|plate|panel|scheme|note)\b)"
                    r"([A-Z][A-Za-z-]*(?: [A-Za-z][A-Za-z-]*){0,5}\.\s+)"
                    r"(?:[A-Z]{2,}\s+)?[A-Za-z][a-z]+\b", re.ASCII)


# A relation and grouping are necessary but not sufficient. Exclude prose,
# links, continuations and note labels before requesting physical corroboration.
def display_candidate(block: ObservedBlock) -> bool:
    if (block.role not in ("text", "footnote") or block.parent or not block.bbox
            or block.asset_path or block.literal is not None or block.reported_continuation
            or any(s.kind != "text" or s.link_target or not set(s.styles) <= {"subscript", "superscript"}
                   for s in block.spans)):
        return False
    value = "".join(s.text for s in block.spans).strip()
    return bool(len(value) <= 256 and re.search(r"[=≥≤∈≠]", value)
                and re.search(r"[({\[]", value) and re.search(r"[+−∗′ˆ]", value)
                and not re.match(r"\d+[.)]\s", value)
                and re.fullmatch(r"[A-Za-zα-ωΑ-Ω∆0-9 (){}\[\]+−∗′ˆ¯=≥≤∈≠,.'/^_-]+", value)
                and not re.search(r"\b(?:if|to|in|of|is|as|on|by|at|it|we|or|be|an|no|do|so)\b", value, re.I)
                and all(word in ("max", "min", "lim", "sup", "inf")
                        for span in block.spans for word in re.findall(r"[A-Za-z]{3,}", span.text)))


# Bounded mathematical groups with detached accents or primes. These
# cannot safely be reconstructed by attaching the accent to the last letter.
_ACCENT_GROUP = re.compile(
    r"\[[0-9α-ωΑ-Ωa-zA-Z ,+−-]{1,48}\] *[¯ˆ]|"
    r"\([α-ωΑ-Ω](?:['′])?(?: *, *[α-ωΑ-Ω]['′]?)+\)|"
    r"\{[α-ωΑ-Ωa-zA-Z0-9 +−/()=-]{1,128}[ˆ¯] *\}")


def accent_groups(span: ObservedSpan) -> Iterator[tuple[int, str]]:
    if span.kind == "text" and not span.styles and not span.link_target:
        for match in _ACCENT_GROUP.finditer(span.text):
            value = match[0]
            if (re.search(r"['′ˆ¯]", value) and not re.search(r"[a-zA-Z]{4,}", value)
                    and re.search(r"[α-ωΑ-Ω+−=]", value)):
                yield match.start(), value


def presentation_blocks(evidence: ExtractionEvidence) -> tuple[ObservedBlock, ...]:
    """Derive only corroborated runs. Native coverage still sees the unmodified spans."""
    if not evidence.editorial:
        return evidence.blocks
    by_span: dict[str, list[tuple[str, int, str]]] = {}
    tagged: set[tuple[str, str, int]] = set()
    corroborated = {b.locator: a.locator + " " + c.locator for b, a, c in run_in_candidates(evidence.blocks)}
    for loc, kind, offset, value in evidence.editorial:
        if kind == "run_in":
            require(offset == 0 and corroborated.get(loc) == value, "invalid run-in evidence")
        require(kind in ("italic", "raised", "inline", "between", "review", "terminal", "run_in", "display", "formula") and bool(value)
                and type(offset) is int and (loc, kind, offset) not in tagged,
                "invalid editorial observation")
        tagged.add((loc, kind, offset))
        if kind in ("italic", "raised", "formula"):
            by_span.setdefault(loc, []).append((kind, offset, value))
    result: list[ObservedBlock] = []
    for b in evidence.blocks:
        spans: list[ObservedSpan] = []
        for s in b.spans:
            runs = by_span.pop(s.locator, [])
            if not runs:
                spans.append(s)
                continue
            if runs[0][0] == "formula":
                valid = set(accent_groups(s))
                cursor = 0
                for tag, pos, value in runs:
                    require(tag == "formula" and pos >= cursor and (pos, value) in valid,
                            "invalid formula range")
                    if cursor < pos:
                        spans.append(replace(s, text=s.text[cursor:pos], locator=f"{s.locator}/run/{cursor}"))
                    spans.append(replace(s, kind="math", text=value, locator=f"{s.locator}/formula/{pos}"))
                    cursor = pos + len(value)
                if cursor < len(s.text):
                    spans.append(replace(s, text=s.text[cursor:], locator=f"{s.locator}/run/{cursor}"))
                continue
            require(not s.styles and s.link_target is None and b.role == "text", "invalid typographic source")
            if runs[0][0] == "raised":
                word, mark = runs[0][2].split(":")
                require(len(runs) == 1 and s.kind == "math" and raised_word(s.text) == (word, mark),
                        "invalid raised marker")
                spans.extend((ObservedSpan(s.locator + "/word", "text", word, (), None),
                              ObservedSpan(s.locator + "/mark", "text", mark, ("superscript",), None)))
                continue
            start = 0
            for tag, offset, value in runs:
                require(s.kind == "text" and tag == "italic" and start <= offset and bool(value.strip())
                        and s.text.startswith(value, offset), "invalid typographic range")
                if start < offset:
                    spans.append(replace(s, text=s.text[start:offset], locator=f"{s.locator}/run/{start}"))
                spans.append(replace(s, text=value, styles=("italic",), locator=f"{s.locator}/run/{offset}"))
                start = offset + len(value)
            if start < len(s.text):
                spans.append(replace(s, text=s.text[start:], locator=f"{s.locator}/run/{start}"))
        result.append(replace(b, spans=tuple(spans)))
    require(not by_span, "unknown typographic locator")
    return tuple(result)


def raised_word(text: str) -> tuple[str, str] | None:
    match = re.fullmatch(r"\\(?:mathbf|mathrm|text)\{([a-z]{2,})\}\^\{([0-9]+)\}", "".join(text.split()))
    return (match[1], match[2]) if match else None


def _math_note(block: ObservedBlock) -> bool:
    return (block.role == "footnote" and block.parent is None and block.reported_continuation is not True
            and block.asset_path is None and block.literal is None and len(block.spans) == 1
            and block.spans[0].kind == "math" and not block.spans[0].styles
            and block.spans[0].link_target is None and bool(block.spans[0].text.strip()))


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
    margins = running_margins(evidence)
    effective = presentation_blocks(evidence)
    seen: dict[str, ObservedBlock] = {}
    locators: set[str] = set()
    children: dict[str, list[ObservedBlock]] = {}
    asset_paths = {a.path for a in evidence.assets}
    inline = {loc: path for loc, kind, _, path in evidence.editorial or () if kind == "inline"}
    require(all(loc in inline and offset == 0 and value in (".", ",", ";", ":")
                for loc, kind, offset, value in evidence.editorial or () if kind == "terminal"),
            "invalid inline punctuation")
    displays = {loc: path for loc, kind, _, path in evidence.editorial or () if kind == "display"}
    require(len(displays) == sum(kind == "display" for _, kind, _, _ in evidence.editorial or ())
            and displays.keys() <= {b.locator for b in evidence.blocks if display_candidate(b)}
            and all(0 < width <= 240000 for _, kind, width, _ in evidence.editorial or () if kind == "display"),
            "invalid display evidence")
    images = set(inline.values()) | set(displays.values())
    require(len(inline) == sum(kind == "inline" for _, kind, _, _ in evidence.editorial or ())
            and all(f"{loc}/formula/{pos}" in inline for loc, kind, pos, _ in evidence.editorial or ()
                    if kind == "formula"), "invalid inline binding")
    if inline or displays:
        mathematical = {s.locator for b in effective for s in b.spans if s.kind == "math"}
        require(inline.keys() <= mathematical and all(
            a.path == f"rendered/{a.evidence.sha256}.png" for a in evidence.assets if a.path in images)
            and all(0 < width <= 121000 for _, kind, width, _ in evidence.editorial or () if kind == "inline"),
            "invalid inline evidence")
    require(len(asset_paths) == len(evidence.assets)
            and asset_paths == images | {b.asset_path for b in evidence.blocks if b.asset_path is not None},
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
    confirmed = _confirmed(evidence, page_boundaries(evidence.blocks)) if evidence.pdf_boundaries else {}
    leaders: dict[int, int] = {}
    for index, (block, decision) in enumerate(zip(evidence.blocks, decisions)):
        require(decision.action in _ACTIONS and isinstance(decision.reason, str)
                and bool(decision.reason.strip()), "invalid block decision")
        descendants = children.get(block.locator, [])
        unit = None
        require(block.locator not in displays or decision.action == "preserve", "unexpected display decision")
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
            header = (block.role == "header" and block.parent is None
                      and block.literal is None and block.asset_path is None)
            reference = (block.role == "reference" and block.parent is None
                         and block.literal is None and block.asset_path is None
                         and any(s.text.strip() for s in block.spans))
            listing = (block.role == "code" and block.parent is None) or (
                block.role == "visual_body" and block.parent is not None
                and seen[block.parent].role == "code")
            code = (listing and not block.spans
                    and block.literal is None and block.bbox is not None
                    and block.asset_path == f"code/{index}.png")
            require(not descendants and (code if listing else visual or folio or header or reference
                                         or _math_note(block) or block.locator in displays or block.locator in margins),
                    "unsupported preserve disposition")
        elif decision.action in ("translate", "continue"):
            require(block.role in _LINGUISTIC and not descendants and block.literal is None
                    and block.asset_path is None, "unsupported translate disposition")
            if decision.action == "translate":
                require(block.reported_continuation is not True or (index in confirmed
                        and _separate_fragment(evidence.blocks, confirmed[index], index)),
                        "unsupported translate disposition")
                leader = len(prepared)
            elif index in confirmed:
                previous = confirmed[index]
                require(previous in leaders, "missing corroborated predecessor")
                leader = leaders[previous]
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
                leader = leaders[previous]
            leaders[index] = leader
            block = effective[index]
            selection = tuple(SelectedPiece(s.locator, 0, len(s.text), s.text) for s in block.spans)
            unit = prepare_block_unit(block, source_sha256=source_sha256, native_sha256=native_sha256,
                                      reference_sha256=reference_sha256, selection=selection,
                                      require_math=False, allow_literal_links=True, allow_literal_subscripts=True,
                                      allow_inline_styles=True, protect_braces=True)
            if decision.action == "continue":
                initial = prepared[leader].unit
                if initial is None:
                    raise ValueError("[R5-UNIT-001] missing continuation unit")
                continuations.setdefault(leader, [initial]).append(unit)
                unit = None
        prepared.append(PreparedBlock(decision, unit))
    for index, fragments in continuations.items():
        prepared[index] = replace(prepared[index], unit=combine_continued_units(tuple(fragments)))
    styled = frozenset(s.locator for block in effective for s in block.spans if s.styles)
    for index, item in enumerate(prepared):
        if item.unit is None:
            continue
        try:
            protected = protect_variables(item.unit, styled)
        except ProtectedUnitError as exc:
            raise ProtectedUnitError(f"{exc} at {item.decision.locator}") from exc
        prepared[index] = replace(item, unit=protected)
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
    Only corroborated page boundaries authorize automatic joins.
    """
    margins = running_margins(evidence)
    decisions: list[BlockDecision] = []
    candidates = page_boundaries(evidence.blocks)
    confirmed = _confirmed(evidence, candidates)
    displays = {loc for loc, kind, _, _ in evidence.editorial or () if kind == "display"}
    for index, block in enumerate(evidence.blocks):
        action: BlockAction
        if block.role in ("reference", "header") or block.locator in margins:
            # Preserve each fragment in place, even across pages. Never infer a join.
            action = "preserve"
        elif index in confirmed and decisions[confirmed[index]].action in ("translate", "continue"):
            if _separate_fragment(evidence.blocks, confirmed[index], index) and block.role == "text":
                action = "translate"
                notice = "Revisar continuidad conservada por separado en " + block.locator
                if notice not in scientific_problems:
                    scientific_problems += (notice,)
            else:
                action = "continue"
        elif block.reported_continuation is True or index in candidates:
            action = "unresolved"
        elif _math_note(block) or block.locator in displays:
            action = "preserve"
        elif block.role in _LINGUISTIC:
            action = "translate"
        elif block.role == "code" and block.asset_path is not None:
            action = "preserve"
        elif block.role in _GROUPS:
            action = "group"
        elif block.role == "page_number" and not block.spans:
            action = "unresolved"
        elif block.role in ("visual_body", "equation", "page_number"):
            action = "preserve"
        else:
            action = "unresolved"
        decisions.append(BlockDecision(block.locator, action, "observed-role:" + action))
    for i in confirmed:
        if decisions[i].action == "continue" and evidence.blocks[i].role == "caption":
            notice = "Revisar prosa recuperada de leyenda en " + evidence.blocks[i].locator
            if notice not in scientific_problems:
                scientific_problems += (notice,)
    if any(b.role == "page_number" and any(s.locator == b.locator + "/pdfium" for s in b.spans)
           for b in evidence.blocks):
        notice = "Número recuperado de la capa digital. Verificar su función en el original."
        if notice not in scientific_problems:
            scientific_problems += (notice,)
    warning = "Código conservado como imagen. Verificar límites del recorte con el original."
    if any(b.role == "code" for b in evidence.blocks) and warning not in scientific_problems:
        scientific_problems += (warning,)
    existing = set(scientific_problems)
    scientific_problems += tuple(w for w in _relation_warnings(evidence.blocks) if w not in existing)
    if evidence.editorial is not None:
        warnings = [f"Revisar {value} en {loc}" for loc, kind, _, value in evidence.editorial if kind == "review"]
        warnings.extend(f"Revisar leyenda compuesta como prosa en {loc}"
                        for loc, kind, _, _ in evidence.editorial if kind == "run_in")
        warnings.extend(note_groups(evidence.blocks)[1])
        warnings.extend(f"Verificar elemento marginal sin corroboración en {b.locator}" for b in evidence.blocks
                        if b.role in ("header", "footer") and b.locator not in margins)
        scientific_problems = tuple(dict.fromkeys((*scientific_problems, *warnings)))
    # Compound scripts may encode a misread formula or raised prose.
    existing = set(scientific_problems)
    notices = (f"Revisar índice compuesto en {b.locator}" for b in evidence.blocks
               if any(len(s.styles) > 1 and SCRIPT_STYLES.intersection(s.styles) for s in b.spans))
    scientific_problems += tuple(w for w in notices if w not in existing)
    plan = identity({
        **({"editorial": evidence.editorial} if evidence.editorial is not None else {}),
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
