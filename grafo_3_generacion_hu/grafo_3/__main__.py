"""__main__.py — Punto de entrada para python -m grafo_3."""
from __future__ import annotations

import uvicorn

from grafo_3.app import app

if __name__ == "__main__":
    uvicorn.run(
        "grafo_3.app:app",
        host="0.0.0.0",
        port=8005,
        reload=False,
        log_config=None,
    )
