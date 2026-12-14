"""Provider-neutral translation boundary for an already prepared document."""
from collections.abc import Callable
import re

from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import RestoredUnit, require


def translate_document(
    document: PreparedDocument,
    translate: Callable[[PreparedDocument], tuple[RestoredUnit, ...]],
) -> tuple[RestoredUnit, ...]:
    """Consume one selected producer, not an execution permit or closure proof."""
    units = document.require_complete_units()
    require(len({u.digest for u in units}) == len(units), "duplicate document unit")
    restored = translate(document)
    require(isinstance(restored, tuple) and len(restored) == len(units),
            "translated document coverage differs")
    require(all(isinstance(r, RestoredUnit) and r.unit_digest == u.digest
                and r.scientific_admission == "NOT_EVALUATED"
                and re.fullmatch(r"[0-9a-f]{64}", r.objective_digest) is not None
                for u, r in zip(units, restored, strict=True)), "translated unit identity differs")
    require(len({r.objective_digest for r in restored}) == len(restored),
            "duplicate translated objective")
    return restored
