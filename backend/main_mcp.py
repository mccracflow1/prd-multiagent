"""Entrypoint MCP Server — puerto 8001 (streamable-http)."""
from __future__ import annotations

import logging
import re

from backend.config import settings
from backend.mcp_server.server import mcp

_MCP_TRANSPORT = "streamable-http"

# ─────────────────────────────────────────────────────────────────────────────
# Logging filter
# ─────────────────────────────────────────────────────────────────────────────

class _SuppressMCPNoise(logging.Filter):
    """Suppress low-interest MCP access-log lines.

    Filtered patterns:
    - ``DELETE /mcp`` — protocol session teardown (Podman containers).
    """

    _SKIP: re.Pattern[str] = re.compile(r'"DELETE /mcp HTTP')

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        return not self._SKIP.search(record.getMessage())


def _install_mcp_log_filter() -> None:
    """Attach :class:`_SuppressMCPNoise` to the uvicorn access logger."""
    logging.getLogger("uvicorn.access").addFilter(_SuppressMCPNoise())


# Install at import time so the filter is active before uvicorn starts.
_install_mcp_log_filter()


# ─────────────────────────────────────────────────────────────────────────────
# Entrypoint
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    """Start the MCP server using settings from the environment."""
    mcp.run(
        transport=_MCP_TRANSPORT,
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
    )


if __name__ == "__main__":
    main()
