"""
Excepciones de dominio propias del gateway.
Equivalente a ExternalActException.cs / UnautorizedException.cs en .NET.
"""


class ExternalServiceException(Exception):
    """Excepción lanzada cuando un servicio externo responde con error."""

    def __init__(self, message: str) -> None:
        super().__init__(f"ExternalServiceException: {message}")


class UnauthorizedException(Exception):
    """Excepción lanzada cuando el usuario no está autorizado."""

    def __init__(self, message: str) -> None:
        super().__init__(f"UnauthorizedException: {message}")
