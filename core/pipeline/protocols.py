# core/pipeline/protocols.py
from typing import List, Protocol
from core.ast.models import ASTNode, TranslationUnit


class ParserProtocol(Protocol):
    def parse(self, file_path: str) -> List[ASTNode]: ...


class DocumentRepositoryProtocol(Protocol):
    def save_batch(self, job_id: str, units: List[TranslationUnit]) -> None: ...


class PassthroughSink(Protocol):
    """
    Puerto de infraestructura para nodos estructurales.
    
    Contrato de Resiliencia:
    Si sink() retorna normalmente, el nodo se considera persistido.
    Si no puede garantizar la persistencia de forma síncrona, DEBE lanzar una excepción.
    """
    def sink(self, node: ASTNode) -> None:
        ...