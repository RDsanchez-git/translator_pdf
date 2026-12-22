"""Read-only comparison of captured prose against the indexed digital layer."""
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import groupby
import re
from typing import Iterable, Iterator, Literal
from unicodedata import normalize

from core.extraction.coverage import PageGeometry, is_leaf
from core.extraction.document_evidence import ExtractionEvidence, ObservedBlock


Change = Literal["source_only", "capture_only", "possible_duplicate", "replacement"]


@dataclass(frozen=True, slots=True)
class Difference:
    """Half-open offsets on normalized text, never PDFium character indices."""
    kind: Change
    source: tuple[int, int]
    capture: tuple[int, int]


@dataclass(frozen=True, slots=True)
class BlockComparison:
    locator: str
    state: Literal["equal", "different", "anchored_prose", "uncertain",
                   "visual", "recovered", "protected"]
    # Physical indices in reading-stream order. No source text in diagnostics.
    indices: tuple[int, ...]
    differences: tuple[Difference, ...] = ()
    # Intervals between prose anchors are always unverified, even when short.
    protected_gaps: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True, slots=True)
class PageComparison:
    source_sha256: str
    native_sha256: str
    page_number: int
    has_comparable_text: bool
    blocks: tuple[BlockComparison, ...]
    unassigned: tuple[int, ...]
    uncertain: tuple[int, ...]


_LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})


def _normalize(value: str) -> str:
    return " ".join(normalize("NFC", value).translate(_LIGATURES).split())


def _extra(value: str, start: int, end: int) -> Change:
    part = value[start:end].strip()
    # Only inspect the immediate neighbours, even with a very long shared prefix.
    left = start - int(start > 0 and value[start-1] == " ")
    right = end + int(end < len(value) and value[end] == " ")
    if part and (value.endswith(part, 0, left) or value.startswith(part, right)):
        return "possible_duplicate"
    return "capture_only"


def _differences(source: str, capture: str) -> tuple[Difference, ...]:
    # Trim equal edges in linear time. Never run a quadratic diff on a whole book
    # or on an unbounded repetitive interval. Fall back to one localized change.
    left = 0
    size = min(len(source), len(capture))
    while left < size and source[left] == capture[left]:
        left += 1
    end, stop = len(source), len(capture)
    while left < min(end, stop) and source[end-1] == capture[stop-1]:
        end -= 1
        stop -= 1
    if end == left:
        return (Difference(_extra(capture, left, stop), (left, left), (left, stop)),)
    if stop == left:
        return (Difference("source_only", (left, end), (left, left)),)
    if max(end-left, stop-left) > 1024:
        return (Difference("replacement", (left, end), (left, stop)),)
    changes = []
    for tag, i, j, k, m in SequenceMatcher(None, source[left:end], capture[left:stop],
                                           autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        kind: Change = (_extra(capture, left+k, left+m) if tag == "insert" else
                "source_only" if tag == "delete" else "replacement")
        changes.append(Difference(kind, (left+i, left+j), (left+k, left+m)))
    return tuple(changes)


def _anchors(source: str, parts: list[str]) -> tuple[tuple[int, int], ...] | None:
    """Earliest and latest non-overlapping placements must coincide.

    Empty outer parts denote leading/trailing protected content. Unprotected
    edges must match the physical edges. Never claim the intervening text.
    """
    starts = []
    cursor = 0
    for i, part in enumerate(parts):
        if not part and 0 < i < len(parts)-1:
            return None
        pos = len(source)-len(part) if i == len(parts)-1 else source.find(part, cursor)
        if pos < cursor or (i == 0 and pos != 0) or not source.startswith(part, pos):
            return None
        starts.append(pos)
        cursor = pos + len(part)
    cursor = len(source)
    for i in reversed(range(len(parts))):
        pos = source.rfind(parts[i], 0, cursor) if i else 0
        if pos != starts[i]:
            return None
        cursor = pos
    gaps = tuple((starts[i]+len(parts[i]), starts[i+1]) for i in range(len(parts)-1))
    return gaps if all(source[a:b].strip() for a, b in gaps) else None


def _compare(block: ObservedBlock, physical: str, indices: tuple[int, ...],
             uncertain: bool) -> BlockComparison:
    loc = block.locator
    if block.asset_path is not None:
        return BlockComparison(loc, "visual", indices)
    if any(s.locator == loc + "/pdfium" for s in block.spans):
        return BlockComparison(loc, "recovered", indices)
    parts = [_normalize("".join(s.text for s in spans)) if prose else None
             for prose, spans in groupby(block.spans, key=lambda s: s.kind == "text")]
    if not parts or not any(parts):
        return BlockComparison(loc, "protected" if None in parts else "uncertain", indices)
    source = _normalize(physical)
    if uncertain or not source:
        return BlockComparison(loc, "uncertain", indices)
    if None in parts:
        # Collapse consecutive protected spans into one unknown interval.
        anchors = [part for part in parts if part is not None]
        if parts[0] is None:
            anchors.insert(0, "")
        if parts[-1] is None:
            anchors.append("")
        gaps = _anchors(source, anchors)
        if gaps is None:
            return BlockComparison(loc, "uncertain", indices)
        # A protected span cannot silently absorb a sequence of prose words.
        # This is a reason to abstain even for legitimate multi-word formulae.
        if any(re.search(r"[^\W\d_] [^\W\d_]", source[a:b]) for a, b in gaps):
            return BlockComparison(loc, "uncertain", indices, protected_gaps=gaps)
        return BlockComparison(loc, "anchored_prose", indices, protected_gaps=gaps)
    capture = parts[0]
    assert capture is not None
    if capture == source:
        return BlockComparison(loc, "equal", indices)
    return BlockComparison(loc, "different", indices, _differences(source, capture))


def _page(native: str, geometry: PageGeometry, blocks: Iterable[ObservedBlock]) -> PageComparison:
    leaves = {b.locator: b for b in blocks if is_leaf(b)}
    streams: dict[str, list[str]] = {loc: [] for loc in leaves}
    indices: dict[str, list[int]] = {loc: [] for loc in leaves}
    doubt = set(geometry.unlocated_blocks)
    unassigned: list[int] = []
    uncertain: list[int] = []
    previous = None
    pending: list[int] = []
    for index, item in enumerate(geometry.locations):
        char = item.character
        if char.index != index or any(loc not in leaves for loc in item.locators):
            raise ValueError("[R5-COV-001] inconsistent index or locator")
        value = chr(char.codepoint) if 0 < char.codepoint <= 0x10FFFF else ""
        if (item.disposition in ("space", "generated") and value.isspace()
                and not char.mapping_error):
            pending.append(index)
            continue
        if item.disposition == "control" and value == "\x02":
            pending.append(index)
            continue
        controls = [i for i in pending if geometry.locations[i].character.codepoint == 2]
        if item.disposition in ("candidate", "partial"):
            loc, = item.locators
            stream = streams[loc]
            if (previous == loc and controls and len(pending) == 1
                    and stream[-1].isalpha() and value.isalpha()):
                controls.clear()  # PDF word-break marker between letters.
            elif previous == loc and pending:
                stream.append(" ")
            elif stream and previous != loc:
                # Never join across an intervening block or unreadable glyph.
                doubt.add(loc)
            if controls:
                uncertain.extend(controls)
                doubt.add(loc)
            if item.disposition == "partial":
                doubt.add(loc)
                uncertain.append(index)
            stream.append(value)
            indices[loc].append(index)
            previous = loc
        else:
            uncertain.extend(controls)
            previous = None
            if item.disposition == "unassigned":
                unassigned.append(index)
            elif item.disposition not in ("outside", "unpainted"):
                uncertain.append(index)
                doubt.update(item.locators)
                # A failed map at either edge must not turn the remaining
                # string into a false match. Keep the physical index unowned.
                if not item.locators and char.bbox is not None:
                    x, y, r, bottom = char.bbox
                    for key, leaf in leaves.items():
                        box = leaf.bbox
                        if box and box[0] < r and x < box[2] and box[1] < bottom and y < box[3]:
                            doubt.add(key)
        pending.clear()
    uncertain.extend(i for i in pending if geometry.locations[i].character.codepoint == 2)
    results = tuple(_compare(b, "".join(streams[k]), tuple(indices[k]), k in doubt)
                    for k, b in leaves.items())
    return PageComparison(geometry.source_sha256, native, geometry.page_number,
                          geometry.has_comparable_text, results,
                          tuple(unassigned), tuple(uncertain))


def compare_capture(evidence: ExtractionEvidence, pages: Iterable[PageGeometry]) -> Iterator[PageComparison]:
    """Consume the geometry of this capture once, in physical page order."""
    groups = groupby(evidence.blocks, key=lambda block: block.page_number)
    group = next(groups, None)
    count = 0
    for count, page in enumerate(pages, 1):
        if (page.source_sha256 != evidence.source.sha256 or page.native_sha256 != evidence.native.sha256
                or page.page_number != count
                or count > len(evidence.pages) or evidence.pages[count-1].number != count
                or (group and group[0] < count)):
            raise ValueError("[R5-COV-001] inconsistent capture or page order")
        if group and group[0] == count:
            yield _page(evidence.native.sha256, page, group[1])
            group = next(groups, None)
        else:
            yield _page(evidence.native.sha256, page, ())
    if count != len(evidence.pages) or group is not None or not count:
        raise ValueError("[R5-COV-001] incomplete geometry")
