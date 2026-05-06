"""
Middleware de logging de origen CORS.
Equivalente a CorsOriginMiddleware.cs en .NET.
"""

import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)


class CorsLoggingMiddleware(BaseHTTPMiddleware):
    """
    Registra el origen de cada petición entrante.
    Equivalente a CorsOriginMiddleware en .NET.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        origin = request.headers.get("origin", "unknown")
        logger.info("[CorsLogging] Request desde origen: %s", origin)
        response = await call_next(request)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Inyecta cabeceras de seguridad en cada respuesta.
    Equivalente al middleware inline de Program.cs (.NET) que configura
    Content-Security-Policy y elimina X-Frame-Options.
    """

    def __init__(self, app, dominio_tech_app: str = "") -> None:
        super().__init__(app)
        self._dominio = dominio_tech_app

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        
        # Eliminar X-Frame-Options si existe
        if "x-frame-options" in response.headers:
            del response.headers["x-frame-options"]
        
        # Agregar Content-Security-Policy
        csp = f"frame-ancestors 'self' {self._dominio}".strip()
        response.headers["Content-Security-Policy"] = csp
        
        return response
