"""Top-level entry point for the grafo_0_diagnostico service.

Delegates to grafo_0.__main__:main. Use `uv run grafo-0` or
`uv run python -m grafo_0` instead of this file in production.
"""
from __future__ import annotations

import uvicorn

_HOST = "0.0.0.0"
_PORT = 8002


def main() -> None:
    """Start the grafo_0 service via uvicorn."""
    uvicorn.run(
        "grafo_0.app:app",
        host=_HOST,
        port=_PORT,
        reload=False,
        log_config=None,  # structlog maneja el logging
    )


if __name__ == "__main__":
    main()
