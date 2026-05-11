"""FastAPI application — grafo_1_elicitacion service.

Puerto: 8003
DB:     botsquad_grafo1
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from grafo_1.config import get_settings
from grafo_1.observabilidad.logging import configure_logging
from grafo_1.observabilidad.trazas import configure_tracing

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan handler: inicializa recursos al arrancar y los libera al detener.

    Orden de inicialización:
      1. Logging estructurado
      2. Trazas distribuidas (OTel)
      3. MCP Client (fallo graceful — leer_contexto_inicial tiene fallback)
      4. Checkpointer PostgreSQL (AsyncConnectionPool con reconexión automática)
      5. Compilar grafo y registrar singleton
    """
    settings = get_settings()

    # 1. Logging estructurado
    configure_logging(settings.log_level, settings.log_format)

    # 2. Trazas distribuidas
    configure_tracing(otlp_endpoint=settings.otel_exporter_otlp_endpoint)

    logger.info("grafo_1_elicitacion.iniciando", puerto=8003)

    # 3. MCP Client
    from grafo_1.herramientas.mcp_cliente import mcp_client

    try:
        await mcp_client.initialize(settings.mcp_server_url)
        logger.info("grafo_1_elicitacion.mcp_cliente.listo")
    except Exception as exc:
        logger.warning("grafo_1_elicitacion.mcp_cliente.fallo_inicializacion", error=str(exc))

    # 4 + 5. Checkpointer PostgreSQL + compilar grafo
    try:
        from psycopg_pool import AsyncConnectionPool
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

        from grafo_1.grafo import compile_graph
        from grafo_1.servicios.lanzador import set_graph

        def _on_reconnect_failed(exc: BaseException) -> None:
            logger.error("grafo_1_elicitacion.pool.reconexion_fallida", error=str(exc))

        # Pool con autocommit=True — necesario para CREATE INDEX CONCURRENTLY en setup()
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

        logger.info("grafo_1_elicitacion.listo")
        yield  # ← pool permanece abierto mientras la app sirve requests
        logger.info("grafo_1_elicitacion.deteniendo")

        await pool.close()

    except Exception as exc:
        logger.warning("grafo_1_elicitacion.checkpointer.fallo", error=str(exc))
        logger.info("grafo_1_elicitacion.listo_sin_checkpointer")
        yield
        logger.info("grafo_1_elicitacion.deteniendo")


def create_app() -> FastAPI:
    """Factory de la aplicación FastAPI."""
    settings = get_settings()

    app = FastAPI(
        title="Grafo 1 — Elicitación Funcional",
        description="Servicio de elicitación funcional con SSE y LangGraph",
        version="1.0.0",
        lifespan=lifespan,
    )

    # --- CORS ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:4200", "http://localhost:4201"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Routers ---
    from grafo_1.routers import hitl as hitl_router
    from grafo_1.routers import lanzar as lanzar_router
    from grafo_1.routers import websocket as ws_router

    app.include_router(ws_router.router)
    app.include_router(hitl_router.router)
    app.include_router(lanzar_router.router)

    # --- Health endpoints ---
    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready", tags=["health"])
    async def ready() -> dict[str, Any]:
        checks: dict[str, str] = {}

        # PostgreSQL check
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

        # MCP check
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

    # --- Prometheus metrics endpoint ---
    @app.get("/metrics", tags=["observability"])
    async def metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
