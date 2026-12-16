from typing import Protocol, runtime_checkable

from core.execution.models import ExecutionEnvelope


@runtime_checkable
class ResourceMonitorPort(Protocol):
    """
    Puerto hexagonal para monitoreo de recursos del execution plane.
    Implementación concreta en infra/os/resource_monitor.py.
    """
    def get_current_rss_mb(self) -> float: ...
    def check_envelope(self, envelope: ExecutionEnvelope) -> None: ...
