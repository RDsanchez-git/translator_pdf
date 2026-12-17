# core/pipeline/protocols.py
from typing import List, Protocol
from core.ast.models import ASTNode


class ParserProtocol(Protocol):
    def parse(self, file_path: str) -> List[ASTNode]: ...
