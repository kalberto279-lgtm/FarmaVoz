"""Excepciones de dominio: la UI las captura y muestra mensajes claros."""


class FarmaVozError(Exception):
    """Error base de la aplicación."""


class ValidationError(FarmaVozError):
    """Dato de entrada inválido."""


class NotFoundError(FarmaVozError):
    """El registro solicitado no existe."""


class InsufficientStockError(FarmaVozError):
    """No hay existencias suficientes para completar la operación."""


class AuthError(FarmaVozError):
    """Usuario o contraseña incorrectos, o permiso insuficiente."""


class PrescriptionRequiredError(FarmaVozError):
    """El medicamento exige receta médica y no se registró."""
