"""Entry point: python -m grafo_4"""
import uvicorn
from grafo_4.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "grafo_4.app:create_app",
        factory=True,
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
        log_level=settings.log_level.lower(),
    )
