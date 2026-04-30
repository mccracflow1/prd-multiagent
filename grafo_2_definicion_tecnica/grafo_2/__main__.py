"""__main__.py — Punto de entrada para python -m grafo_2."""
from __future__ import annotations

import uvicorn

from grafo_2.app import app

if __name__ == "__main__":
    uvicorn.run(
        "grafo_2.app:app",
        host="0.0.0.0",
        port=8004,
        reload=False,
        log_config=None,
    )
