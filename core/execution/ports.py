from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from core.execution.models import ExecutionEnvelope


@dataclass(frozen=True)
class ProjectionRecord:
    node_id: str
    normalized_response: str
    projection_version: int


@runtime_checkable
class MaterializedPlanePort(Protocol):
    """Lectura de proyecciones verificadas para el ensamblado histórico."""

    def get_assemblable_chunks(
        self, document_id: str, ast_hash: str, expected_node_ids: list[str],
        required_projection_v: int,
    ) -> list[ProjectionRecord]: ...


@runtime_checkable
class ResourceMonitorPort(Protocol):
    """
    Puerto hexagonal para monitoreo de recursos del execution plane.
    Implementación concreta en infra/os/resource_monitor.py.
    """
    def get_current_rss_mb(self) -> float: ...
    def check_envelope(self, envelope: ExecutionEnvelope) -> None: ...
