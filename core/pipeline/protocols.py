# core/pipeline/protocols.py
from typing import List, Protocol
from core.ast.models import ASTNode


class ParserProtocol(Protocol):
    def parse(self, file_path: str) -> List[ASTNode]: ...


class PassthroughSink(Protocol):
    """
    Puerto de infraestructura para nodos estructurales.
    
    Contrato de Resiliencia:
    Si sink() retorna normalmente, el nodo se considera persistido.
    Si no puede garantizar la persistencia de forma síncrona, DEBE lanzar una excepción.
    """
    def sink(self, node: ASTNode) -> None:
        ...