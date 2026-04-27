"""FastAPI application — grafo_0_diagnostico service."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from grafo_0.config import get_settings
from grafo_0.observabilidad.logging import configure_logging
from grafo_0.observabilidad.trazas import configure_tracing

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan handler: inicializa recursos al arrancar y los libera al detener.

    T007: El AsyncPostgresSaver se mantiene abierto durante toda la vida del servicio,
    de modo que el checkpointer esté disponible para las llamadas ainvoke / astream_events.
    """
    settings = get_settings()

    # 1. Logging estructurado
    configure_logging(settings.log_level, settings.log_format)

    # 2. Trazas distribuidas
    configure_tracing(otlp_endpoint=settings.otel_exporter_otlp_endpoint)

    logger.info("grafo_0_diagnostico.iniciando", puerto=8002)

    # 3. MCP Client — debe inicializarse antes del grafo para que leer_adrs funcione.
    #    Si el MCP Server no está disponible, se registra un warning y se continúa
    #    (leer_adrs tiene fallo graceful y retornará adrs_contexto=[]).
    from grafo_0.herramientas.mcp_cliente import mcp_client

    try:
        await mcp_client.initialize(settings.mcp_server_url)
    except Exception as exc:
        logger.warning("grafo_0_diagnostico.mcp_cliente.fallo_inicializacion", error=str(exc))

    # 4. Checkpointer PostgreSQL — kept open for the entire lifetime of the service.
    #    Usamos AsyncConnectionPool explícito con reconexión automática para sobrevivir
    #    reinicios de PostgreSQL o terminaciones administrativas de conexiones (AdminShutdown).
    #    Si la DB no está disponible, el servicio arranca de todos modos (para tests).
    try:
        from psycopg_pool import AsyncConnectionPool
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

        from grafo_0.grafo import compile_graph
        from grafo_0.servicios.lanzador import set_graph

        def _on_reconnect_failed(exc: BaseException) -> None:
            logger.error("grafo_0_diagnostico.pool.reconexion_fallida", error=str(exc))

        pool = AsyncConnectionPool(
            conninfo=settings.database_url,
            min_size=2,
            max_size=settings.db_pool_size,
            reconnect_failed=_on_reconnect_failed,
            open=False,
        )
        await pool.open()

        saver = AsyncPostgresSaver(pool)
        await saver.setup()

        # Compilar el grafo con el checkpointer y registrar el singleton
        graph = compile_graph(saver)
        set_graph(graph)

        logger.info("grafo_0_diagnostico.listo")
        yield  # ← pool permanece abierto mientras la app sirve requests
        logger.info("grafo_0_diagnostico.deteniendo")

        await pool.close()

    except Exception as exc:
        logger.warning("grafo_0_diagnostico.checkpointer.fallo", error=str(exc))
        # Arranca sin checkpointer — útil en tests con InMemorySaver inyectado
        logger.info("grafo_0_diagnostico.listo_sin_checkpointer")
        yield
        logger.info("grafo_0_diagnostico.deteniendo")


def create_app() -> FastAPI:
    """Factory de la aplicación FastAPI."""
    settings = get_settings()

    app = FastAPI(
        title="Grafo 0 — Diagnóstico y Comprensión",
        description="Servicio de diagnóstico y comprensión de ideas con WebSocket y LangGraph",
        version="1.0.0",
        lifespan=lifespan,
    )

    # --- CORS ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:4200"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Routers ---
    from grafo_0.routers import hitl as hitl_router
    from grafo_0.routers import lanzar as lanzar_router
    from grafo_0.routers import websocket as ws_router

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
        status_code = 200 if all_ok else 503
        result: dict[str, Any] = {
            "status": "ready" if all_ok else "not_ready",
            "checks": checks,
        }

        if not all_ok:
            from fastapi import HTTPException

            raise HTTPException(status_code=status_code, detail=result)

        return result

    # --- Prometheus metrics endpoint ---
    @app.get("/metrics", tags=["observability"])
    async def metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
