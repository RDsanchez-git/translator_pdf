"""Retained W4.2 independent witnesses for historical parser and Tectonic.

The foreground OCR/G3/G5 witness was retired in R5 increment 15.C.
No private corpus, credentials or paid calls.
"""
import os
from pathlib import Path
import shutil

import fitz
import pytest

from apps.compiler.tectonic_runner import HostTectonicRunner
from apps.compiler.tex_builder import TexBuilder
from core.ast.enums import ContentNodeType, HeadingLevel
from core.ast.models import HeadingPayload
from core.compiler.rendering.context import RenderContextFactory
from core.compiler.rendering.models import RenderUnit
from core.document_profile.models import InferredDocumentProfile, PageLayout


# The normal local suite remains usable without a native compiler. The CI
# physical step explicitly sets this flag and MUST fail if Tectonic is absent.
pytestmark = pytest.mark.integration


@pytest.fixture
def require_physical_compiler():
    required = os.getenv("PPPR_G4_REQUIRE_PHYSICAL_PDF") == "1"
    if shutil.which("tectonic") is None:
        if required:
            pytest.fail("PPPR_G4_PHYSICAL_TECTONIC_UNAVAILABLE")
        pytest.skip("Physical G5 witness requires Tectonic on PATH")


@pytest.mark.usefixtures("require_physical_compiler")
def test_typed_protected_content_and_math_survive_real_compilation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Separate G5 witness: the physical parser is NOT claimed to recover
    # arbitrary CODE/TABLE structures from untagged source PDFs.
    monkeypatch.setenv("APP_ROOT", str(tmp_path))
    units = [
        RenderUnit("code", ContentNodeType.CODE, "value_1 = 5% & $"),
        RenderUnit("table", ContentNodeType.TABLE_SIMPLE, "left_col & right_col"),
        RenderUnit("math", ContentNodeType.PARAGRAPH, r"Formula $x^2+1$."),
    ]
    profile = InferredDocumentProfile(layout=PageLayout.SINGLE_COLUMN, document_type=None)
    tex = TexBuilder(RenderContextFactory.create(profile)).build(units)
    assert r"$x^2+1$" in tex
    result = HostTectonicRunner().compile(tex, output_dir=str(tmp_path))
    with fitz.open(result) as compiled:
        text = " ".join(" ".join(page.get_text().split()) for page in compiled)
        assert "value_1 = 5% & $" in text
        assert "left_col & right_col" in text
        assert "Formula" in text
        assert "$x^2+1$" not in text
        assert "x" in text and "2" in text and "+ 1" in text.replace("+1", "+ 1")


def test_historical_lab_title_remains_unverified_and_rejected(tmp_path: Path) -> None:
    """Replay the original source classification and G5 rejection, without I/O to G3."""
    from apps.bootstrap.pipeline_factory import build_extraction_pipeline

    source = tmp_path / "historical_smoke.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=595, height=842)
        page.insert_text((62, 88), "Scientific translation pipeline operational test", fontsize=16)
        sentences = (
            "The scientific method relies on observable evidence and careful measurement.",
            "Researchers record observations before drawing conclusions from the data.",
            "A reproducible process makes it easier to compare results across teams.",
            "This document is a laboratory fixture and contains no protected equations.",
        )
        for i, sentence in enumerate(sentences):
            page.insert_text((62, 145 + 41 * i), sentence, fontsize=11)
        doc.save(str(source))

    ast = build_extraction_pipeline().parse(str(source))
    headings = [node for node in ast if node.node_type == ContentNodeType.HEADING]
    assert len(headings) == 1
    heading = headings[0]
    assert isinstance(heading.payload, HeadingPayload)
    assert heading.payload.content == "Scientific translation pipeline operational test"
    assert heading.payload.heading_level == HeadingLevel.UNKNOWN
    unit = RenderUnit(
        node_id=heading.node_id, node_type=ContentNodeType.HEADING,
        content=heading.payload.content, heading_level=heading.payload.heading_level,
    )
    profile = InferredDocumentProfile(layout=PageLayout.SINGLE_COLUMN, document_type=None)
    with pytest.raises(ValueError, match="PPPR_G4_HEADING_LEVEL_UNVERIFIED"):
        TexBuilder(RenderContextFactory.create(profile)).build([unit])
