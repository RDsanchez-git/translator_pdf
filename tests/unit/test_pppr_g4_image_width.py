"""Gate 4 Wave 4.2: image width uncertainty at real G5 boundaries.

Exercises the physical adapter, mapper, render factory and TexBuilder. No Tectonic or scientific quality is claimed.
"""
from hashlib import sha256
from math import inf, nan

import pytest

from core.compiler.rendering.mapper import RenderAssetAdapter, RenderGeometryAdapter
from apps.compiler.tex_builder import TexBuilder
from core.ast.enums import ContentNodeType, TranslationStrategy
from core.ast.models import (
    ASTNode, ImagePayload, NodeMetadata, PhysicalRegion,
)
from core.compiler.rendering.context import RenderContextFactory
from core.compiler.rendering.mapper import DefaultRenderUnitMapper
from core.compiler.rendering.models import AssetReference, RenderGeometry, RenderUnit
from core.document_profile.models import (
    InferredDocumentProfile, PageLayout, ProfileDiagnostics, SamplingCoverage,
)
from core.domain.document import BoundingBox


_DIGEST = sha256(b"fixture").hexdigest()
_ASSET = "data/assets/" + _DIGEST + ".png"


def _profile() -> InferredDocumentProfile:
    return InferredDocumentProfile(
        layout=PageLayout.DOUBLE_COLUMN, document_type=None,
        physical_diagnostics=ProfileDiagnostics(
            layout_confidence=1.0, type_confidence=1.0,
            sampling_coverage=SamplingCoverage.STRICT_SCOPE,
        ),
    )


def _region(width: float | None) -> PhysicalRegion:
    return PhysicalRegion(
        source_document="source.pdf", page_number=1,
        bbox=BoundingBox(x0=10, y0=20, x1=70, y1=50),
        page_width=width, page_height=100,
    )


def _image(regions: tuple[PhysicalRegion, ...]) -> ASTNode:
    return ASTNode(
        node_id="figure-1", sequence_id=1, node_type=ContentNodeType.IMAGE,
        strategy=TranslationStrategy.PASSTHROUGH,
        payload=ImagePayload(asset_path=_ASSET),
        metadata=NodeMetadata(physical_regions=regions),
    )


def _mapper() -> DefaultRenderUnitMapper:
    return DefaultRenderUnitMapper(RenderGeometryAdapter(), RenderAssetAdapter())


@pytest.mark.unit
@pytest.mark.parametrize(
    ("page_width", "environment"),
    [(200.0, r"\begin{figure}"), (80.0, r"\begin{figure*}")],
)
def test_attested_narrow_and_wide_image(
    page_width: float, environment: str,
) -> None:
    unit = _mapper().map_to_unit([_image((_region(page_width),))], "")
    assert unit.geometry is not None
    assert unit.asset == AssetReference(path=_ASSET)
    tex = TexBuilder(RenderContextFactory.create(_profile())).build([unit])
    assert environment in tex
    assert "PPPR_G4_IMAGE_WIDTH_UNVERIFIED" not in tex
    assert "assets/" + _DIGEST + ".png" in tex


@pytest.mark.unit
@pytest.mark.parametrize("regions", [
    (),
    (_region(None),),
    (_region(200), _region(200)),
    (_region(50),),  # bbox outside the accredited page
])
def test_absent_or_ambiguous_physical_image_width_is_not_verified_narrow(
    regions: tuple[PhysicalRegion, ...],
) -> None:
    unit = _mapper().map_to_unit([_image(regions)], "")
    assert unit.geometry is None
    tex = TexBuilder(RenderContextFactory.create(_profile())).build([unit])
    assert r"\begin{figure}" in tex
    assert r"\begin{figure*}" not in tex
    assert "% [PPPR_G4_IMAGE_WIDTH_UNVERIFIED] [NODE_ID: 'figure-1']" in tex


@pytest.mark.unit
@pytest.mark.parametrize("geometry", [
    None,
    RenderGeometry(0.1, 0.1, 0.0, 0.3, 1),
    RenderGeometry(0.1, 0.1, -0.2, 0.3, 1),
    RenderGeometry(0.1, 0.1, 1.1, 0.3, 1),
    RenderGeometry(0.1, 0.1, nan, 0.3, 1),
    RenderGeometry(0.1, 0.1, inf, 0.3, 1),
    RenderGeometry(0.9, 0.1, 0.4, 0.3, 1),
    RenderGeometry(0.1, 0.1, 0.3, 0.3, 0),
    RenderGeometry(nan, 0.1, 0.3, 0.3, 1),
])
def test_invalid_width_emits_attributable_safe_tex_comment(
    geometry: RenderGeometry | None,
) -> None:
    node_id = "image\n\\input{private.tex}"
    unit = RenderUnit(
        node_id=node_id, node_type=ContentNodeType.IMAGE,
        content=r"\input{private.tex}", geometry=geometry,
        asset=AssetReference(path=_ASSET),
    )
    tex = TexBuilder(RenderContextFactory.create(_profile())).build([unit])
    assert r"\begin{figure}" in tex
    assert r"\begin{figure*}" not in tex
    # Metadata is intentionally retained inside a TeX comment. Only the
    # non-comment lines can contain active commands from the renderer.
    active_lines = [line for line in tex.splitlines() if not line.startswith("%")]
    assert all(r"\input{private.tex}" not in line for line in active_lines)
    assert f"% [NODE_ID: {ascii(node_id)}] [TYPE: image]" in tex.splitlines()
    comment_lines = [
        line for line in tex.splitlines()
        if line.startswith("% [PPPR_G4_IMAGE_WIDTH_UNVERIFIED]")
    ]
    assert comment_lines == [
        f"% [PPPR_G4_IMAGE_WIDTH_UNVERIFIED] [NODE_ID: {ascii(node_id)}]"
    ]
    assert tex.splitlines().count(r"\end{document}") == 1


@pytest.mark.unit
def test_single_column_does_not_require_an_image_span_decision() -> None:
    profile = InferredDocumentProfile(
        layout=PageLayout.SINGLE_COLUMN, document_type=None,
        physical_diagnostics=ProfileDiagnostics(
            layout_confidence=1.0, type_confidence=1.0,
            sampling_coverage=SamplingCoverage.STRICT_SCOPE,
        ),
    )
    unit = _mapper().map_to_unit([_image(())], "")
    assert unit.asset == AssetReference(path=_ASSET)
    tex = TexBuilder(RenderContextFactory.create(profile)).build([unit])
    assert r"\begin{figure}" in tex
    assert r"\begin{figure*}" not in tex
    assert "PPPR_G4_IMAGE_WIDTH_UNVERIFIED" not in tex
    assert "assets/" + _DIGEST + ".png" in tex
