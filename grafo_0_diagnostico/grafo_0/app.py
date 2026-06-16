"""FastAPI application — grafo_0_diagnostico service."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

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
        from psycopg.rows import dict_row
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

        # Run migrations with CONCURRENTLY indexes using autocommit=True.
        # CREATE INDEX CONCURRENTLY cannot run inside a transaction.
        async with pool.connection() as conn:
            await conn.set_autocommit(True)
            conn.row_factory = dict_row
            async with conn.cursor() as cur:
                # Migration 0: checkpoint_migrations table
                await cur.execute(
                    "CREATE TABLE IF NOT EXISTS checkpoint_migrations (v INTEGER PRIMARY KEY)"
                )
                # Check current version
                await cur.execute(
                    "SELECT v FROM checkpoint_migrations ORDER BY v DESC LIMIT 1"
                )
                row = await cur.fetchone()
                version = row["v"] if row else -1

                # Migrations 1-4: tables (no CONCURRENTLY)
                table_migrations = [
                    ("checkpoints", """CREATE TABLE IF NOT EXISTS checkpoints (
                        thread_id TEXT NOT NULL, checkpoint_ns TEXT NOT NULL DEFAULT '',
                        checkpoint_id TEXT NOT NULL, parent_checkpoint_id TEXT, type TEXT,
                        checkpoint JSONB NOT NULL, metadata JSONB NOT NULL DEFAULT '{}',
                        PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
                    )"""),
                    ("checkpoint_blobs", """CREATE TABLE IF NOT EXISTS checkpoint_blobs (
                        thread_id TEXT NOT NULL, checkpoint_ns TEXT NOT NULL DEFAULT '',
                        channel TEXT NOT NULL, version TEXT NOT NULL, type TEXT NOT NULL,
                        blob BYTEA, PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
                    )"""),
                    ("checkpoint_writes", """CREATE TABLE IF NOT EXISTS checkpoint_writes (
                        thread_id TEXT NOT NULL, checkpoint_ns TEXT NOT NULL DEFAULT '',
                        checkpoint_id TEXT NOT NULL, task_id TEXT NOT NULL, idx INTEGER NOT NULL,
                        channel TEXT NOT NULL, type TEXT, blob BYTEA NOT NULL,
                        PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
                    )"""),
                ]
                for i, (name, sql) in enumerate(table_migrations, start=1):
                    if version < i:
                        await cur.execute(sql)
                        await cur.execute(
                            "INSERT INTO checkpoint_migrations (v) VALUES (%s) ON CONFLICT DO NOTHING",
                            (i,),
                        )

                # Migration 5: empty
                if version < 5:
                    await cur.execute("SELECT 1")
                    await cur.execute(
                        "INSERT INTO checkpoint_migrations (v) VALUES (%s) ON CONFLICT DO NOTHING",
                        (5,),
                    )

                # Migrations 6-8: CREATE INDEX CONCURRENTLY (requires autocommit)
                # These MUST run with autocommit=True which we set on the connection above
                index_migrations = [
                    (6, "CREATE INDEX CONCURRENTLY IF NOT EXISTS checkpoints_thread_id_idx ON checkpoints(thread_id)"),
                    (7, "CREATE INDEX CONCURRENTLY IF NOT EXISTS checkpoint_blobs_thread_id_idx ON checkpoint_blobs(thread_id)"),
                    (8, "CREATE INDEX CONCURRENTLY IF NOT EXISTS checkpoint_writes_thread_id_idx ON checkpoint_writes(thread_id)"),
                ]
                for v, sql in index_migrations:
                    if version < v:
                        try:
                            await cur.execute(sql)
                            await cur.execute(
                                "INSERT INTO checkpoint_migrations (v) VALUES (%s) ON CONFLICT DO NOTHING",
                                (v,),
                            )
                        except Exception as idx_err:
                            # Index might already exist with different name, ignore
                            if "already exists" not in str(idx_err):
                                raise

                # Migration 9: ALTER TABLE
                if version < 9:
                    await cur.execute(
                        "ALTER TABLE checkpoint_writes ADD COLUMN IF NOT EXISTS task_path TEXT NOT NULL DEFAULT ''"
                    )
                    await cur.execute(
                        "INSERT INTO checkpoint_migrations (v) VALUES (%s) ON CONFLICT DO NOTHING",
                        (9,),
                    )

        saver = AsyncPostgresSaver(pool)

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
        allow_origins=["http://localhost:4200", "http://localhost:4201"],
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
