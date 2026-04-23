"""Entrypoint API REST — puerto 8000."""
import uvicorn

from backend.config import settings


def main() -> None:
    uvicorn.run(
        "backend.api.app:create_app",
        factory=True,
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
