from typing import Protocol, List, Optional
from core.ast.models import ASTNode, HeadingPayload
from core.ast.enums import ContentNodeType
from core.compiler.rendering.models import RenderUnit, RenderGeometry, AssetReference

class GeometryExtractorProtocol(Protocol):
    def extract(self, node: ASTNode) -> Optional[RenderGeometry]: ...

class AssetExtractorProtocol(Protocol):
    def extract(self, node: ASTNode) -> Optional[AssetReference]: ...

class RenderUnitMapper(Protocol):
    def map_to_unit(self, nodes: List[ASTNode], final_text: str) -> RenderUnit: ...

class DefaultRenderUnitMapper(RenderUnitMapper):
    _TYPE_PRIORITY = {
        ContentNodeType.IMAGE: 100,
        ContentNodeType.TABLE_COMPLEX: 90,
        ContentNodeType.TABLE_SIMPLE: 80,
        ContentNodeType.DISPLAY_EQUATION: 70,
        ContentNodeType.CODE: 60,
        ContentNodeType.HEADING: 50,
        ContentNodeType.LIST: 40,
        ContentNodeType.CAPTION: 30,
        ContentNodeType.PARAGRAPH: 20,
        ContentNodeType.INLINE_EQUATION: 10,
    }

    def __init__(self, geom_extractor: GeometryExtractorProtocol, asset_extractor: AssetExtractorProtocol):
        self._geom_extractor = geom_extractor
        self._asset_extractor = asset_extractor

    def _resolve_primary_type(self, nodes: List[ASTNode]) -> ContentNodeType:
        if not nodes:
            return ContentNodeType.PARAGRAPH
        return max(nodes, key=lambda n: self._TYPE_PRIORITY.get(n.node_type, 0)).node_type

    def map_to_unit(self, nodes: List[ASTNode], final_text: str) -> RenderUnit:
        if not nodes:
            raise ValueError("No se puede mapear una lista de nodos vacía a un RenderUnit.")

        primary_type = self._resolve_primary_type(nodes)
        
        # TODO: Cálculo de envolvente espacial (Hull Bounding Box) para chunks 1:N.
        # Actualmente se utiliza el nodo de mayor prioridad semántica como proxy topológico.
        # En iteraciones futuras (ej. perfiles IEEE/Springer), unificar las geometrías relativas 
        # para evitar solapamientos si el chunk abarca media página.
        primary_node = next((n for n in nodes if n.node_type == primary_type), nodes[0])

        return RenderUnit(
            node_id=primary_node.node_id,
            node_type=primary_type,
            content=final_text,
            geometry=self._geom_extractor.extract(primary_node),
            asset=self._asset_extractor.extract(primary_node),
            heading_level=(
                primary_node.payload.heading_level
                if primary_type == ContentNodeType.HEADING
                and isinstance(primary_node.payload, HeadingPayload)
                else None
            ),
        )


class RenderGeometryAdapter:
    """Only verified per-page PhysicalRegion dimensions can become G5 geometry.

    Legacy parallel bboxes and fixed Letter page dimensions do not attest
    physical coordinates; multi-region or partial geometry stays unverified.
    """

    def extract(self, node) -> RenderGeometry | None:
        from math import isfinite

        regions = node.metadata.physical_regions
        if len(regions) != 1:
            return None
        region = regions[0]
        bbox = region.bbox
        if bbox is None:
            return None
        values = (bbox.x0, bbox.y0, bbox.x1, bbox.y1)
        if not all(isfinite(v) for v in values):
            return None

        if bbox.is_normalized:
            if not (0 <= bbox.x0 < bbox.x1 <= 1 and 0 <= bbox.y0 < bbox.y1 <= 1):
                return None
            x0, y0, x1, y1 = values
        else:
            width, height = region.page_width, region.page_height
            if (width is None or height is None
                    or not isfinite(width) or not isfinite(height)
                    or width <= 0 or height <= 0
                    or not (0 <= bbox.x0 < bbox.x1 <= width)
                    or not (0 <= bbox.y0 < bbox.y1 <= height)):
                return None
            x0, y0, x1, y1 = (
                bbox.x0 / width, bbox.y0 / height,
                bbox.x1 / width, bbox.y1 / height,
            )
        return RenderGeometry(
            relative_x=x0, relative_y=y0,
            relative_width=x1 - x0, relative_height=y1 - y0,
            page_number=region.page_number,
        )


class RenderAssetAdapter:
    """Extrae AssetReference desde ImagePayload para el compiler."""

    def extract(self, node) -> AssetReference | None:
        from core.ast.enums import ContentNodeType
        if node.node_type != ContentNodeType.IMAGE:
            return None
        payload = node.payload
        asset_path = getattr(payload, "asset_path", None)
        if not asset_path:
            return None
        alt_text = getattr(payload, "alt_text", None)
        return AssetReference(
            path=asset_path,
            alt_text=alt_text,
            label=None,
            mime_type="image/png",
        )
