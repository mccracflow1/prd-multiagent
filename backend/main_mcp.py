"""Entrypoint MCP Server — puerto 8001 (streamable-http)."""
from backend.config import settings
from backend.mcp.server import mcp


def main() -> None:
    mcp.run(
        transport="streamable-http",
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
    )


if __name__ == "__main__":
    main()
