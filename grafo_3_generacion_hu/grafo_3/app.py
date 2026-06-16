"""app.py — FastAPI application del Grafo 3: Generación de HU.

Puerto: 8005 (container) / 8006 (host — el host 8005 está reservado por Windows HTTP.SYS)
DB:     botsquad_grafo3
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from grafo_3.config import get_settings
from grafo_3.observabilidad.logging import configure_logging
from grafo_3.observabilidad.trazas import configure_tracing

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan: inicializa recursos al arrancar y los libera al detener."""
    settings = get_settings()

    configure_logging(settings.log_level, settings.log_format)
    configure_tracing(otlp_endpoint=settings.otel_exporter_otlp_endpoint)

    logger.info("grafo_3_generacion_hu.iniciando", puerto_container=8005, puerto_host=8006)

    # MCP Client
    from grafo_3.herramientas.mcp_cliente import mcp_client

    try:
        await mcp_client.initialize(settings.mcp_server_url)
        logger.info("grafo_3_generacion_hu.mcp_cliente.listo")
    except Exception as exc:
        logger.warning("grafo_3_generacion_hu.mcp_cliente.fallo", error=str(exc))

    # PostgreSQL checkpointer + compilar grafo
    try:
        from psycopg_pool import AsyncConnectionPool
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

        from grafo_3.grafo import compile_graph
        from grafo_3.servicios.lanzador import set_graph

        def _on_reconnect_failed(exc: BaseException) -> None:
            logger.error("grafo_3_generacion_hu.pool.reconexion_fallida", error=str(exc))

        # Pool setup (autocommit para CREATE INDEX CONCURRENTLY en setup())
        setup_pool = AsyncConnectionPool(
            conninfo=settings.database_url,
            min_size=1,
            max_size=2,
            kwargs={"autocommit": True},
            open=False,
        )
        await setup_pool.open()
        setup_saver = AsyncPostgresSaver(setup_pool)
        await setup_saver.setup()
        await setup_pool.close()

        # Pool normal para operaciones del grafo
        pool = AsyncConnectionPool(
            conninfo=settings.database_url,
            min_size=2,
            max_size=settings.db_pool_size,
            reconnect_failed=_on_reconnect_failed,
            open=False,
        )
        await pool.open()

        saver = AsyncPostgresSaver(pool)
        graph = compile_graph(saver)
        set_graph(graph)

        logger.info(
            "grafo_3_generacion_hu.checkpointer.conectado",
            db=settings.database_url.split("@")[-1],
            pool_min=2,
            pool_max=settings.db_pool_size,
        )
        logger.info("grafo_3_generacion_hu.listo")
        yield
        logger.info("grafo_3_generacion_hu.deteniendo")
        await pool.close()
        logger.info("grafo_3_generacion_hu.pool.cerrado")

    except Exception as exc:
        logger.warning(
            "grafo_3_generacion_hu.checkpointer.fallo",
            error=str(exc),
            grafo_activo=False,
        )
        logger.info("grafo_3_generacion_hu.listo_sin_checkpointer")
        yield
        logger.info("grafo_3_generacion_hu.deteniendo")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Grafo 3 — Generación de HU",
        description="Servicio de generación de Historias de Usuario con SSE y LangGraph",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:4200", "http://localhost:4201"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from grafo_3.routers import hitl as hitl_router
    from grafo_3.routers import lanzar as lanzar_router
    from grafo_3.routers import websocket as ws_router

    app.include_router(ws_router.router)
    app.include_router(hitl_router.router)
    app.include_router(lanzar_router.router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready", tags=["health"])
    async def ready() -> dict[str, Any]:
        settings = get_settings()
        checks: dict[str, str] = {}

        try:
            import asyncpg

            conn = await asyncpg.connect(
                settings.database_url.replace("postgresql+asyncpg://", "postgresql://"),
                timeout=3,
            )
            await conn.fetchval("SELECT 1")
            await conn.close()
            checks["postgresql"] = "ok"
        except Exception as exc:
            checks["postgresql"] = f"error: {exc}"

        try:
            import httpx

            async with httpx.AsyncClient(timeout=3) as client:
                resp = await client.get(f"{settings.mcp_server_url}/health")
                checks["mcp_server"] = "ok" if resp.status_code == 200 else f"error: {resp.status_code}"
        except Exception as exc:
            checks["mcp_server"] = f"error: {exc}"

        all_ok = all(v == "ok" for v in checks.values())
        result: dict[str, Any] = {
            "status": "ready" if all_ok else "not_ready",
            "checks": checks,
        }

        if not all_ok:
            from fastapi import HTTPException

            raise HTTPException(status_code=503, detail=result)

        return result

    @app.get("/metrics", tags=["observability"])
    async def metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
