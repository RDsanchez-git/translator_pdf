"""Read-only, page-streamed diagnostics for an admitted capture."""
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from typing import Iterable, Literal

from core.extraction.document_evidence import ExtractionEvidence
from core.extraction.text_coverage import Change, PageComparison, compare_capture


@dataclass(frozen=True, slots=True)
class CoverageNotice:
    code: str
    page: int
    count: int = 1
    locator: str | None = None
    first_index: int | None = None
    # First difference of this kind in the block, normalized half-open offsets.
    source: tuple[int, int] | None = None
    capture: tuple[int, int] | None = None


@dataclass(frozen=True, slots=True)
class CoverageReport:
    state: Literal["OBSERVED", "FAILED"]
    pages: int = 0
    blocks: tuple[tuple[str, int], ...] = ()
    notices: tuple[CoverageNotice, ...] = ()


_CODES: dict[Change, str] = {
    "source_only": "R5-COV-001",
    "capture_only": "R5-COV-002",
    "possible_duplicate": "R5-COV-003",
    "replacement": "R5-COV-004",
}


def summarize_coverage(pages: Iterable[PageComparison]) -> CoverageReport:
    """Keep counts and locations, never the text or a document-wide glyph array."""
    counts: Counter[str] = Counter()
    notices: list[CoverageNotice] = []
    total = 0
    for page in pages:
        total += 1
        number = page.page_number
        if not page.has_comparable_text:
            notices.append(CoverageNotice("R5-COV-007", number))
        for code, indices in (("R5-COV-005", page.unassigned), ("R5-COV-006", page.uncertain)):
            if indices:
                notices.append(CoverageNotice(code, number, len(indices), first_index=indices[0]))
        for block in page.blocks:
            counts[block.state] += 1
            if block.state == "uncertain":
                notices.append(CoverageNotice("R5-COV-008", number, locator=block.locator))
            if block.differences:
                frequencies = Counter(d.kind for d in block.differences)
                for diff in block.differences:
                    count = frequencies.pop(diff.kind, 0)
                    if count:
                        notices.append(CoverageNotice(_CODES[diff.kind], number, count, block.locator,
                                                      source=diff.source, capture=diff.capture))
    if not total:
        raise ValueError("empty coverage report")
    return CoverageReport("OBSERVED", total, tuple(sorted(counts.items())), tuple(notices))


def inspect_capture(evidence: ExtractionEvidence) -> CoverageReport:
    # Keep profiles/doctor independent of native library availability.
    from infra.adapters.pdfium_coverage import inspect_geometry

    with closing(inspect_geometry(evidence)) as pages:
        return summarize_coverage(compare_capture(evidence, pages))
