"""Factory de la aplicación FastAPI."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .logging_filters import install_suppress_access_noise
from ..config import settings
from ..database import engine
from ..models.domain import Base  # noqa: F401  (ensures tables are registered)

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

install_suppress_access_noise()

_API_TITLE = "BotSquad Studio API"
_API_VERSION = "0.1.0"
_API_DESCRIPTION = "API REST para el portal BotSquad Studio (canal aplicación)."


# ─────────────────────────────────────────────────────────────────────────────
# Lifespan
# ─────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:  # noqa: ARG001
    """Create DB tables on startup; dispose engine on shutdown.

    Note: In production use Alembic migrations instead of ``create_all``.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


# ─────────────────────────────────────────────────────────────────────────────
# Router registration helper
# ─────────────────────────────────────────────────────────────────────────────

def _register_routers(app: FastAPI, prefix: str = "") -> None:
    """Include all domain routers into *app*."""
    routers = [
        proyectos.router,
        features.router,
        usuarios.router,
        interrupts.router,
        sesiones.router,
        tandas.router,
        respuestas.router,
        componentes.router,
        tecnologias.router,
        adrs.router,
        nfrs.router,
        artefactos.router,
        planes.router,
        historias.router,
        criterios.router,
        prds.router,
        internal.router,
    ]
    for router in routers:
        app.include_router(router, prefix=prefix)


# ─────────────────────────────────────────────────────────────────────────────
# App factory
# ─────────────────────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """Build and return the configured :class:`FastAPI` application."""
    app = FastAPI(
        title=_API_TITLE,
        version=_API_VERSION,
        description=_API_DESCRIPTION,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _register_routers(app)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "botsquad-studio-api"}

    return app