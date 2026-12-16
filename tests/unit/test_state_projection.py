"""Historical FSM domain state contract, retained while it has consumers."""

from core.execution.state import DocumentState


EXPECTED_TARGET_STATES: tuple[str, ...] = (
    "CREATED",
    "PARSING",
    "PROCESSING",
    "READY_FOR_ASSEMBLY",
    "ASSEMBLING",
    "READY_FOR_COMPILATION",
    "COMPILING",
    "COMPLETED",
)


def test_all_target_document_states_exist() -> None:
    """
    Los estados del dominio histórico siguen disponibles para sus consumidores.

    No exige otra representación de pasos ni una proyección duplicada.
    """
    missing = [name for name in EXPECTED_TARGET_STATES if name not in DocumentState.__members__]
    assert missing == [], (
        f"DocumentState carece de estados normativos: {missing}. "
        f"El modelo de dominio no debe modificarse sin revisar la matriz."
    )