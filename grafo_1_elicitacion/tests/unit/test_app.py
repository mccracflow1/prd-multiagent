"""Unit tests for grafo_1.app — FastAPI app factory, lifespan, and endpoints."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers — build a TestClient that skips the real lifespan DB/MCP setup
# ---------------------------------------------------------------------------

def _patched_client():
    """Return a TestClient with all external lifespan deps mocked out."""
    # We patch at the module level BEFORE importing app so the lifespan
    # uses mocks for everything that touches the network.
    mock_pool = AsyncMock()
    mock_pool.open = AsyncMock()
    mock_pool.close = AsyncMock()

    mock_saver = AsyncMock()
    mock_saver.setup = AsyncMock()

    mock_graph = MagicMock()
    mock_graph.ainvoke = AsyncMock()

    mock_mcp = AsyncMock()
    mock_mcp.initialize = AsyncMock()

    patches = [
        patch("grafo_1.app.configure_logging"),
        patch("grafo_1.app.configure_tracing"),
        patch("grafo_1.herramientas.mcp_cliente.mcp_client", mock_mcp),
        patch("psycopg_pool.AsyncConnectionPool", return_value=mock_pool),
        patch("langgraph.checkpoint.postgres.aio.AsyncPostgresSaver", return_value=mock_saver),
        patch("grafo_1.grafo.compile_graph", return_value=mock_graph),
        patch("grafo_1.servicios.lanzador.set_graph"),
    ]

    for p in patches:
        p.start()

    from grafo_1.app import app
    client = TestClient(app, raise_server_exceptions=False)

    for p in patches:
        p.stop()

    return client


# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def test_health_returns_ok(self):
        from grafo_1.app import app
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# /metrics
# ---------------------------------------------------------------------------

class TestMetricsEndpoint:
    def test_metrics_returns_prometheus_text(self):
        from grafo_1.app import app
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/metrics")
        assert resp.status_code == 200
        assert "text/plain" in resp.headers["content-type"]
        # Prometheus exposition format always starts with # HELP or a metric name
        assert len(resp.content) > 0


# ---------------------------------------------------------------------------
# /ready — dependency injection to avoid real DB/MCP calls
# ---------------------------------------------------------------------------

class TestReadyEndpoint:
    def test_ready_ok_when_all_checks_pass(self):
        from grafo_1.app import app

        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()

        mock_resp = MagicMock()
        mock_resp.status_code = 200

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get = AsyncMock(return_value=mock_resp)
        mock_httpx_client.__aenter__ = AsyncMock(return_value=mock_httpx_client)
        mock_httpx_client.__aexit__ = AsyncMock(return_value=False)

        with (
            patch("asyncpg.connect", new_callable=AsyncMock, return_value=mock_conn),
            patch("httpx.AsyncClient", return_value=mock_httpx_client),
            patch("grafo_1.app.get_settings") as mock_cfg,
        ):
            mock_cfg.return_value.database_url = "postgresql+asyncpg://u:p@localhost/db"
            mock_cfg.return_value.mcp_server_url = "http://mcp"
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/ready")

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ready"
        assert data["checks"]["postgresql"] == "ok"
        assert data["checks"]["mcp_server"] == "ok"

    def test_ready_503_when_db_fails(self):
        from grafo_1.app import app

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_httpx_client = AsyncMock()
        mock_httpx_client.get = AsyncMock(return_value=mock_resp)
        mock_httpx_client.__aenter__ = AsyncMock(return_value=mock_httpx_client)
        mock_httpx_client.__aexit__ = AsyncMock(return_value=False)

        with (
            patch("asyncpg.connect", new_callable=AsyncMock, side_effect=OSError("connection refused")),
            patch("httpx.AsyncClient", return_value=mock_httpx_client),
            patch("grafo_1.app.get_settings") as mock_cfg,
        ):
            mock_cfg.return_value.database_url = "postgresql+asyncpg://u:p@localhost/db"
            mock_cfg.return_value.mcp_server_url = "http://mcp"
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/ready")

        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert detail["status"] == "not_ready"
        assert "error" in detail["checks"]["postgresql"]

    def test_ready_503_when_mcp_fails(self):
        from grafo_1.app import app
        import httpx

        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get = AsyncMock(side_effect=httpx.ConnectError("no route"))
        mock_httpx_client.__aenter__ = AsyncMock(return_value=mock_httpx_client)
        mock_httpx_client.__aexit__ = AsyncMock(return_value=False)

        with (
            patch("asyncpg.connect", new_callable=AsyncMock, return_value=mock_conn),
            patch("httpx.AsyncClient", return_value=mock_httpx_client),
            patch("grafo_1.app.get_settings") as mock_cfg,
        ):
            mock_cfg.return_value.database_url = "postgresql+asyncpg://u:p@localhost/db"
            mock_cfg.return_value.mcp_server_url = "http://mcp"
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/ready")

        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert "error" in detail["checks"]["mcp_server"]


# ---------------------------------------------------------------------------
# create_app — routers and middleware
# ---------------------------------------------------------------------------

class TestCreateApp:
    def test_app_has_cors_middleware(self):
        from grafo_1.app import app
        from fastapi.middleware.cors import CORSMiddleware
        # user_middleware contains Middleware(cls, **kwargs) stacks objects;
        # inspect the .cls attribute to find CORSMiddleware.
        middleware_classes = [m.cls for m in app.user_middleware]
        assert CORSMiddleware in middleware_classes

    def test_app_includes_hitl_routes(self):
        from grafo_1.app import app
        routes = [r.path for r in app.routes]
        assert any("hitl" in r for r in routes)

    def test_app_includes_lanzar_route(self):
        from grafo_1.app import app
        routes = [r.path for r in app.routes]
        assert any("lanzar" in r for r in routes)

    def test_app_includes_ws_route(self):
        from grafo_1.app import app
        routes = [r.path for r in app.routes]
        assert any("ws" in r for r in routes)


# ---------------------------------------------------------------------------
# lifespan — happy path (MCP + DB both succeed)
# ---------------------------------------------------------------------------

class TestLifespanHappy:
    @pytest.mark.asyncio
    async def test_lifespan_initializes_and_yields(self):
        """Lifespan should initialize logging, tracing, MCP, DB, compile graph."""
        from grafo_1.app import lifespan
        from fastapi import FastAPI

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock()
        mock_pool.close = AsyncMock()

        mock_saver = AsyncMock()
        mock_saver.setup = AsyncMock()

        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock()

        mock_graph = MagicMock()

        with (
            patch("grafo_1.app.configure_logging") as mock_log,
            patch("grafo_1.app.configure_tracing") as mock_trace,
            patch("grafo_1.app.get_settings") as mock_cfg,
            patch("grafo_1.herramientas.mcp_cliente.mcp_client", mock_mcp),
            patch("psycopg_pool.AsyncConnectionPool", return_value=mock_pool),
            patch("langgraph.checkpoint.postgres.aio.AsyncPostgresSaver", return_value=mock_saver),
            patch("grafo_1.grafo.compile_graph", return_value=mock_graph),
            patch("grafo_1.servicios.lanzador.set_graph") as mock_set_graph,
        ):
            s = MagicMock()
            s.log_level = "INFO"
            s.log_format = "json"
            s.otel_exporter_otlp_endpoint = ""
            s.mcp_server_url = "http://mcp"
            s.database_url = "postgresql+asyncpg://u:p@localhost/db"
            s.db_pool_size = 5
            mock_cfg.return_value = s

            app_instance = FastAPI()
            async with lifespan(app_instance):
                pass  # yield point — app is "running"

        mock_log.assert_called_once()
        mock_trace.assert_called_once()
        mock_mcp.initialize.assert_awaited_once()
        mock_saver.setup.assert_awaited_once()
        mock_set_graph.assert_called_once_with(mock_graph)
        # Two pools are created (setup_pool + runtime pool); close is called on both.
        assert mock_pool.close.await_count >= 1


# ---------------------------------------------------------------------------
# lifespan — DB failure falls back gracefully
# ---------------------------------------------------------------------------

class TestLifespanFallback:
    @pytest.mark.asyncio
    async def test_lifespan_continues_without_checkpointer_on_db_error(self):
        """If DB setup raises, lifespan still yields (fallback path)."""
        from grafo_1.app import lifespan
        from fastapi import FastAPI

        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock()

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock(side_effect=OSError("DB unreachable"))

        with (
            patch("grafo_1.app.configure_logging"),
            patch("grafo_1.app.configure_tracing"),
            patch("grafo_1.app.get_settings") as mock_cfg,
            patch("grafo_1.herramientas.mcp_cliente.mcp_client", mock_mcp),
            patch("psycopg_pool.AsyncConnectionPool", return_value=mock_pool),
        ):
            s = MagicMock()
            s.log_level = "INFO"
            s.log_format = "json"
            s.otel_exporter_otlp_endpoint = ""
            s.mcp_server_url = "http://mcp"
            s.database_url = "postgresql+asyncpg://u:p@localhost/db"
            s.db_pool_size = 5
            mock_cfg.return_value = s

            app_instance = FastAPI()
            # Should not raise — lifespan catches DB error and yields anyway
            async with lifespan(app_instance):
                pass

    @pytest.mark.asyncio
    async def test_lifespan_continues_when_mcp_init_fails(self):
        """MCP init failure is logged as warning and lifespan continues."""
        from grafo_1.app import lifespan
        from fastapi import FastAPI

        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock(side_effect=RuntimeError("MCP down"))

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock(side_effect=OSError("DB unreachable"))

        with (
            patch("grafo_1.app.configure_logging"),
            patch("grafo_1.app.configure_tracing"),
            patch("grafo_1.app.get_settings") as mock_cfg,
            patch("grafo_1.herramientas.mcp_cliente.mcp_client", mock_mcp),
            patch("psycopg_pool.AsyncConnectionPool", return_value=mock_pool),
        ):
            s = MagicMock()
            s.log_level = "INFO"
            s.log_format = "json"
            s.otel_exporter_otlp_endpoint = ""
            s.mcp_server_url = "http://mcp"
            s.database_url = "postgresql+asyncpg://u:p@localhost/db"
            s.db_pool_size = 5
            mock_cfg.return_value = s

            app_instance = FastAPI()
            async with lifespan(app_instance):
                pass  # must not raise
