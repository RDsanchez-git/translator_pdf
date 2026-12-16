from enum import Enum
from typing import Set
from core.execution.exceptions import IllegalStateTransitionError

# --- 1. ENUMS FSM ---
class DocumentState(Enum):
    CREATED = "CREATED"
    PARSING = "PARSING"
    PROCESSING = "PROCESSING"
    READY_FOR_ASSEMBLY = "READY_FOR_ASSEMBLY"
    ASSEMBLING = "ASSEMBLING"
    READY_FOR_COMPILATION = "READY_FOR_COMPILATION"
    COMPILING = "COMPILING"
    COMPLETED = "COMPLETED"
    
    # SOTA: Desacoplamiento semántico de fallos
    FAILED_RETRYABLE = "FAILED_RETRYABLE" 
    FAILED_FATAL = "FAILED_FATAL"
    CANCELLED = "CANCELLED"
    STALLED = "STALLED"

# --- 2. GRAFO LEGAL ---
# SOTA: Agrupamos los fallos para no repetir código visualmente
_FAILURES = {DocumentState.FAILED_RETRYABLE, DocumentState.FAILED_FATAL}

LEGAL_TRANSITIONS: dict[DocumentState, Set[DocumentState]] = {
    DocumentState.CREATED: {DocumentState.PARSING, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    DocumentState.PARSING: {DocumentState.PROCESSING, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    DocumentState.PROCESSING: {DocumentState.READY_FOR_ASSEMBLY, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    DocumentState.READY_FOR_ASSEMBLY: {DocumentState.ASSEMBLING, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    DocumentState.ASSEMBLING: {DocumentState.READY_FOR_COMPILATION, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    DocumentState.READY_FOR_COMPILATION: {DocumentState.COMPILING, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    DocumentState.COMPILING: {DocumentState.COMPLETED, DocumentState.CANCELLED, DocumentState.STALLED} | _FAILURES,
    
    DocumentState.STALLED: {
        DocumentState.PARSING, DocumentState.PROCESSING, DocumentState.READY_FOR_ASSEMBLY,
        DocumentState.ASSEMBLING, DocumentState.READY_FOR_COMPILATION, DocumentState.COMPILING, 
        DocumentState.CANCELLED
    } | _FAILURES,
    
    # SOTA: Desde un fallo recuperable, un worker puede volver a intentar la fase en la que falló
    DocumentState.FAILED_RETRYABLE: {
        DocumentState.PARSING, DocumentState.PROCESSING, DocumentState.READY_FOR_ASSEMBLY,
        DocumentState.ASSEMBLING, DocumentState.READY_FOR_COMPILATION, DocumentState.COMPILING,
        DocumentState.FAILED_FATAL, DocumentState.CANCELLED
    },
    
    # Terminales reales
    DocumentState.COMPLETED: set(),
    DocumentState.FAILED_FATAL: set(), 
    DocumentState.CANCELLED: set(),
}

TERMINAL_STATES = {
    DocumentState.COMPLETED, 
    DocumentState.FAILED_FATAL, 
    DocumentState.CANCELLED
}

# --- 3. TRANSITION VALIDATOR PURO ---
class FSMValidator:
    @staticmethod
    def validate(old_state: DocumentState, new_state: DocumentState) -> None:
        """SOTA: Validación determinista en memoria. Aborta antes de tocar la DB."""
        allowed_states = LEGAL_TRANSITIONS.get(old_state, set())
        if new_state not in allowed_states:
            raise IllegalStateTransitionError(
                f"Transición FSM ilegal: No se puede mutar de {old_state.value} a {new_state.value}."
            )
