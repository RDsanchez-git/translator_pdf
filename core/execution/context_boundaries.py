"""Fronteras del ensamblado y la resolución de contexto históricos.

NADR-F18-02 §5.6 R20–22 y decisión F18 DC-05. Cada consumidor conserva
su propia interfaz. Este registro sólo documenta las responsabilidades.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContextBoundary:
    context_name: str
    module_path: str
    responsibility: str
    thread_safety: str


MATERIALIZED_PLANE_BOUNDARY = ContextBoundary(
    context_name="MaterializedPlanePort",
    module_path="core/execution/ports.py::MaterializedPlanePort",
    responsibility="Leer proyecciones verificadas para el documento, generación y versión solicitados.",
    thread_safety="Lectura con conexión SQLite confinada al hilo que la creó.",
)

CONTEXT_RESOLVER_BOUNDARY = ContextBoundary(
    context_name="ContextResolver",
    module_path="core/context/context_resolver.py::ContextResolverProtocol",
    responsibility="Resolver la ruta jerárquica y la profundidad de cada identificador de contexto.",
    thread_safety="Lectura del registro sin mutaciones y rutas devueltas como tuplas inmutables.",
)

ASSEMBLY_CONTEXT_BOUNDARY = ContextBoundary(
    context_name="AssemblyContext",
    module_path="core/compiler/assembly_context.py::AssemblyExecutionContext",
    responsibility="Distinguir nodos esperados, materializados y ausentes antes del ensamblado.",
    thread_safety="Contexto inmutable de sólo lectura.",
)

ALL_BOUNDARIES: tuple[ContextBoundary, ...] = (
    MATERIALIZED_PLANE_BOUNDARY,
    CONTEXT_RESOLVER_BOUNDARY,
    ASSEMBLY_CONTEXT_BOUNDARY,
)
