"""Entrypoint MCP Server — puerto 8001 (streamable-http)."""
import logging
import re

from backend.config import settings
from backend.mcp.server import mcp


class _SuppressMCPNoise(logging.Filter):
    """Elimina del log de acceso las peticiones de bajo interés en el MCP server:
    - DELETE /mcp  → cierre de sesión del protocolo MCP streamable-http (containers Podman)
    """
    _SKIP = re.compile(r'"DELETE /mcp HTTP')

    def filter(self, record: logging.LogRecord) -> bool:
        return not self._SKIP.search(record.getMessage())


logging.getLogger("uvicorn.access").addFilter(_SuppressMCPNoise())


def main() -> None:
    mcp.run(
        transport="streamable-http",
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
    )


if __name__ == "__main__":
    main()
