"""Factory de la aplicación FastAPI."""
import logging
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


class _SuppressAccessNoise(logging.Filter):
    """Elimina del log de acceso las peticiones de bajo interés:
    - GET /health  → healthcheck de docker-compose (cada 10 s)
    """
    _SKIP = re.compile(r'"GET /health HTTP')

    def filter(self, record: logging.LogRecord) -> bool:
        return not self._SKIP.search(record.getMessage())


logging.getLogger("uvicorn.access").addFilter(_SuppressAccessNoise())

from ..config import settings
from ..database import engine
from ..models.domain import Base  # asegura que las tablas estén registradas

from .routers import (
    proyectos,
    features,
    usuarios,
    interrupts,
    sesiones,
    tandas,
    respuestas,
    componentes,
    tecnologias,
    adrs,
    nfrs,
    artefactos,
    planes,
    historias,
    criterios,
    prds,
    internal,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — crear tablas si no existen (desarrollo; en producción usar Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="BotSquad Studio API",
        version="0.1.0",
        description="API REST para el portal BotSquad Studio (canal aplicación).",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    prefix = ""
    app.include_router(proyectos.router, prefix=prefix)
    app.include_router(features.router, prefix=prefix)
    app.include_router(usuarios.router, prefix=prefix)
    app.include_router(interrupts.router, prefix=prefix)
    app.include_router(sesiones.router, prefix=prefix)
    app.include_router(tandas.router, prefix=prefix)
    app.include_router(respuestas.router, prefix=prefix)
    app.include_router(componentes.router, prefix=prefix)
    app.include_router(tecnologias.router, prefix=prefix)
    app.include_router(adrs.router, prefix=prefix)
    app.include_router(nfrs.router, prefix=prefix)
    app.include_router(artefactos.router, prefix=prefix)
    app.include_router(planes.router, prefix=prefix)
    app.include_router(historias.router, prefix=prefix)
    app.include_router(criterios.router, prefix=prefix)
    app.include_router(prds.router, prefix=prefix)
    app.include_router(internal.router, prefix=prefix)

    @app.get("/health", tags=["health"])
    async def health():
        return {"status": "ok", "service": "botsquad-studio-api"}

    return app
