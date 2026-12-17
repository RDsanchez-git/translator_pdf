class G3ExternalEffectNotStartedError(ValueError):
    """Proof of local pre-effect rejection, never a post-I/O outcome.

    Permanent admission failures fail once; transient local failures retain
    the bounded retry budget of the existing control plane.
    """

    def __init__(self, message: str, *, permanent: bool = False) -> None:
        super().__init__(message)
        self.permanent = permanent


class CircuitOpenError(Exception):
    """Lanzada cuando el circuito está abierto y rechaza peticiones instantáneamente."""
    def __init__(self, cooldown_remaining: float):
        self.cooldown_remaining = cooldown_remaining
        super().__init__(f"Circuit OPEN. Cooldown remaining: {cooldown_remaining:.1f}s")

class CircuitTripError(Exception):
    """Lanzada por el hilo que provocó la apertura del circuito (la gota que rebalsó el vaso)."""
    pass

class TransientAPIError(Exception):
    """Clasificación estandarizada para fallos de red/API (429, 50x, Timeout)."""
    pass

class TranslationDomainError(Exception):
    """SOTA: Clase base estricta para errores esperados del dominio, separada de errores técnicos (ej. KeyError)."""
    pass

class PermanentQuotaRejection(TranslationDomainError):
    """SOTA: Fallo matemático insalvable o timeout de retención en el bucket de cuotas."""
    pass

class QuotaTimeoutError(TranslationDomainError):
    """SOTA: Timeout de retención excedido esperando disponibilidad de cuota."""
    pass


# =================================================================================
# Proveedores de OCR
# =================================================================================

class DomainException(Exception):
    """Base inmutable para todas las excepciones del dominio del sistema."""
    pass

class ExtractionError(DomainException):
    """Heredado si ocurre un fallo crítico durante el proceso de ingesta o parsing."""
    def __init__(self, message: str, provider_name: str, pdf_path: str):
        super().__init__(f"[{provider_name}] Fallo de extracción en {pdf_path}: {message}")
        self.provider_name = provider_name
        self.pdf_path = pdf_path

class ProviderFailure(ExtractionError):
    """Heredado ante caídas de subprocesos, timeouts de API o fallos de binaries físicos (Tesseract/Drivers)."""
    pass

class LayoutRecoveryError(ExtractionError):
    """Heredado ante corrupciones geométricas o incapacidad de validar invariantes topológicos."""
    pass

class ASTMappingError(DomainException):
    """Heredado ante fallas de traducción estructural desde el Layout físico hacia el AST lógico."""
    def __init__(self, message: str, pdf_path: str):
        super().__init__(f"Fallo en mapeo lógico de AST para {pdf_path}: {message}")
        self.pdf_path = pdf_path


class InferenceProtocolError(Exception):
    """SOTA: Falla base en el contrato de inferencia."""
    pass

class MalformedInferenceResponse(InferenceProtocolError):
    """SOTA: La API devolvió un 200 OK, pero la estructura es inservible."""
    pass

class DialectParsingError(MalformedInferenceResponse):
    """SOTA: El LLM desobedeció el json_mode o la estrategia de respuesta."""
    pass
