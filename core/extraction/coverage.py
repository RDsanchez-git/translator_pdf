"""Physical evidence for an admitted capture. Geometry alone cannot prove fidelity."""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable, Literal
from unicodedata import category

from core.extraction.document_evidence import Box, ObservedBlock


@dataclass(frozen=True, slots=True)
class PhysicalCharacter:
    """Original page-local index and normalized top-left box, without clipping."""
    index: int
    codepoint: int
    bbox: Box | None
    generated: bool
    mapping_error: bool
    render_mode: int | None


Disposition = Literal[
    "candidate", "partial", "ambiguous", "boundary", "unassigned", "missing_region",
    "generated", "space", "unmapped", "control", "invalid_box", "outside", "clipped",
    "no_object", "unpainted", "unknown_mode",
]


@dataclass(frozen=True, slots=True)
class CharacterLocation:
    character: PhysicalCharacter
    disposition: Disposition
    locators: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PageGeometry:
    source_sha256: str
    page_number: int
    locations: tuple[CharacterLocation, ...]
    unlocated_blocks: tuple[str, ...]
    native_sha256: str | None = None

    @property
    def has_comparable_text(self) -> bool:
        return any(item.disposition in ("candidate", "partial", "ambiguous", "boundary",
                                        "unassigned", "missing_region") for item in self.locations)


def _valid(box: Box) -> bool:
    x, y, r, b = box
    return all(map(isfinite, box)) and x < r and y < b


def _locate(char: PhysicalCharacter, regions: list[tuple[str, Box]],
            incomplete: bool) -> CharacterLocation:
    if char.generated:
        return CharacterLocation(char, "generated")
    if char.mapping_error or not 0 < char.codepoint <= 0x10FFFF:
        return CharacterLocation(char, "unmapped")
    value = chr(char.codepoint)
    if category(value) in ("Cs", "Co", "Cn") or value == "\ufffd":
        return CharacterLocation(char, "unmapped")
    if value.isspace():
        return CharacterLocation(char, "space")
    if category(value) in ("Cc", "Cf"):
        return CharacterLocation(char, "control")
    if char.render_mode is None:
        return CharacterLocation(char, "no_object")
    if char.render_mode in (3, 7):
        return CharacterLocation(char, "unpainted")
    if char.render_mode not in (0, 1, 2, 4, 5, 6):
        return CharacterLocation(char, "unknown_mode")
    if char.bbox is None or not _valid(char.bbox):
        return CharacterLocation(char, "invalid_box")
    x, y, r, b = char.bbox
    if r <= 0 or b <= 0 or x >= 1 or y >= 1:
        return CharacterLocation(char, "outside")
    if x < 0 or y < 0 or r > 1 or b > 1:
        return CharacterLocation(char, "clipped")

    # Use actual character extent for edge evidence, never a page-wide margin.
    cx, cy = (x + r) / 2, (y + b) / 2
    centers: list[str] = []
    edges: list[str] = []
    contained = False
    for locator, (left, top, right, bottom) in regions:
        if left <= cx <= right and top <= cy <= bottom:
            centers.append(locator)
            contained = left <= x and r <= right and top <= y and b <= bottom
        elif left < r and right > x and top < b and bottom > y:
            edges.append(locator)
    if len(centers) > 1:
        return CharacterLocation(char, "ambiguous", tuple(centers))
    if centers:
        return CharacterLocation(char, "candidate" if contained else "partial", tuple(centers))
    if edges:
        return CharacterLocation(char, "boundary", tuple(edges))
    return CharacterLocation(char, "missing_region" if incomplete else "unassigned")


def is_leaf(block: ObservedBlock) -> bool:
    """Standalone listings own an asset. A group's visual body owns its region."""
    return block.role not in ("figure", "chart", "table") and (
        block.role != "code" or block.asset_path is not None)


def locate_page(source_sha256: str, page_number: int, blocks: Iterable[ObservedBlock],
                characters: Iterable[PhysicalCharacter], *, native_sha256: str | None = None) -> PageGeometry:
    """One result per physical index. A group and its body never compete."""
    regions: list[tuple[str, Box]] = []
    missing: list[str] = []
    seen: set[str] = set()
    for block in blocks:
        if block.page_number != page_number or block.locator in seen:
            raise ValueError("[R5-GEOM-001] inconsistent page or duplicate locator")
        seen.add(block.locator)
        if not is_leaf(block):
            continue
        box = block.bbox
        if box is None or not _valid(box) or min(box) < 0 or max(box) > 1:
            missing.append(block.locator)
        else:
            regions.append((block.locator, box))
    locations: list[CharacterLocation] = []
    for index, char in enumerate(characters):
        if char.index != index:
            raise ValueError("[R5-GEOM-001] inconsistent physical character sequence")
        locations.append(_locate(char, regions, bool(missing)))
    return PageGeometry(source_sha256, page_number, tuple(locations), tuple(missing), native_sha256)
