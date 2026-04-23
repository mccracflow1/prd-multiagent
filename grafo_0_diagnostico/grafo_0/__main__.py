"""Entry point del servicio grafo_0_diagnostico.

En Windows, Python 3.8+ usa ProactorEventLoop por defecto, que es incompatible
con psycopg en modo async. Se fuerza WindowsSelectorEventLoopPolicy ANTES de
que uvicorn cree su event loop, de modo que AsyncPostgresSaver funcione.

Uso:
    uv run grafo-0          # via [project.scripts]
    uv run python -m grafo_0
"""
from __future__ import annotations

import asyncio
import os
import sys

# Debe ejecutarse antes de importar uvicorn o cualquier módulo async.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

# reload=True es útil en desarrollo local pero problemático en Docker:
# el watchfiles reinicia el proceso mientras AsyncPostgresSaver mantiene
# la conexión abierta, lo que puede corromper el estado del checkpointer.
# Se desactiva por defecto en contenedores y se puede forzar via env var.
_RELOAD = os.getenv("UVICORN_RELOAD", "false").lower() == "true"


def main() -> None:
    uvicorn.run(
        "grafo_0.app:app",
        host="0.0.0.0",
        port=8002,
        reload=_RELOAD,
        log_config=None,  # structlog maneja el logging
    )


if __name__ == "__main__":
    main()
