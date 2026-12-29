"""Read only the original PDF of an admitted digital capture, one page at a time."""
from contextlib import closing
from hashlib import sha256
from itertools import groupby
from math import isfinite
from typing import Callable, Generator, Iterator

import pypdfium2 as pdfium
from pypdfium2 import raw

from core.extraction.coverage import PageGeometry, PhysicalCharacter, locate_page
from core.extraction.document_evidence import Box, ExtractionEvidence, ObservedBlock


def _characters(layer: pdfium.PdfTextPage, visible: Box) -> Iterator[PhysicalCharacter]:
    left, bottom, right, top = visible
    width, height = right - left, top - bottom
    if not all(map(isfinite, (*visible, width, height))) or width <= 0 or height <= 0:
        raise ValueError("[R5-GEOM-001] invalid visible page")
    count = layer.count_chars()
    if count < 0:
        raise RuntimeError("[R5-GEOM-001] character count unavailable")
    for index in range(count):
        generated = raw.FPDFText_IsGenerated(layer.raw, index)
        error = raw.FPDFText_HasUnicodeMapError(layer.raw, index)
        if generated not in (0, 1) or error not in (0, 1):
            raise RuntimeError(f"[R5-GEOM-001] invalid character flags at {index}")
        code = raw.FPDFText_GetUnicode(layer.raw, index)
        obj = raw.FPDFText_GetTextObject(layer.raw, index) if not generated else None
        mode = raw.FPDFTextObj_GetTextRenderMode(obj) if obj else None
        try:
            x, y, r, t = layer.get_charbox(index)
        except pdfium.PdfiumError:
            box = None
        else:
            box = ((x - left) / width, (top - t) / height,
                   (r - left) / width, (top - y) / height)
        yield PhysicalCharacter(index, code, box, bool(generated), bool(error), mode)


def inspect_geometry(evidence: ExtractionEvidence, *,
                     observe: Callable[[pdfium.PdfPage, pdfium.PdfTextPage, PageGeometry,
                                        tuple[ObservedBlock, ...]], None] | None = None) -> Generator[PageGeometry, None, None]:
    """Consume under closing() if stopping early. Even pages without blocks are inspected."""
    source = evidence.source
    if sha256(source.data).hexdigest() != source.sha256:
        raise ValueError("[R5-GEOM-001] source identity mismatch")
    groups = groupby(evidence.blocks, key=lambda block: block.page_number)
    group = next(groups, None)
    try:
        with pdfium.PdfDocument(source.data) as doc:
            if (raw.FPDF_GetSecurityHandlerRevision(doc.raw) != -1 or
                    len(doc) != len(evidence.pages) or not len(doc)):
                raise ValueError("[R5-GEOM-001] inconsistent source document")
            for number, physical in enumerate(evidence.pages, 1):
                if physical.number != number or (group and group[0] < number):
                    raise ValueError("[R5-GEOM-001] inconsistent page order")
                with closing(doc[number - 1]) as page:
                    if page.get_rotation() or page.get_size() != (physical.width_pt, physical.height_pt):
                        raise ValueError(f"[R5-GEOM-001] inconsistent geometry on page {number}")
                    with closing(page.get_textpage()) as layer:
                        blocks = tuple(group[1]) if group and group[0] == number else ()
                        result = locate_page(source.sha256, number, blocks,
                                             _characters(layer, page.get_bbox()),
                                             native_sha256=evidence.native.sha256)
                        if observe is not None:
                            observe(page, layer, result, blocks)
                if group and group[0] == number:
                    group = next(groups, None)
                yield result
            if group is not None:
                raise ValueError("[R5-GEOM-001] blocks outside document")
    except pdfium.PdfiumError as exc:
        raise RuntimeError("[R5-GEOM-001] cannot inspect digital layer") from exc
