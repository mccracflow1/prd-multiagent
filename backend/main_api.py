"""Entrypoint API REST — puerto 8000."""
from __future__ import annotations

import uvicorn

from backend.config import settings

_APP_FACTORY = "backend.api.app:create_app"


def main() -> None:
    """Start the REST API server using settings from the environment."""
    uvicorn.run(
        _APP_FACTORY,
        factory=True,
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
