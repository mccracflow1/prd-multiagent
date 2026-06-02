"""Tests for grafo_2.app — create_app, lifespan, and HTTP endpoints."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_settings(**overrides):
    s = MagicMock()
    s.log_level = "INFO"
    s.log_format = "json"
    s.otel_exporter_otlp_endpoint = "http://otel:4318"
    s.mcp_server_url = "http://mcp:8080"
    s.database_url = "postgresql+asyncpg://user:pass@db:5432/grafo2"
    s.db_pool_size = 10
    for k, v in overrides.items():
        setattr(s, k, v)
    return s


def _noop_lifespan(app):
    """Replace the real lifespan with a no-op so TestClient works without DB."""
    @asynccontextmanager
    async def _lifespan(app) -> AsyncGenerator[None, None]:
        yield
    return _lifespan(app)


# ---------------------------------------------------------------------------
# create_app / structure
# ---------------------------------------------------------------------------

class TestCreateApp:
    def test_returns_fastapi_instance(self) -> None:
        from fastapi import FastAPI
        import grafo_2.app as _mod
        assert isinstance(_mod.app, FastAPI)

    def test_app_title(self) -> None:
        import grafo_2.app as _mod
        assert "Grafo 2" in _mod.app.title

    def test_cors_middleware_present(self) -> None:
        from fastapi.middleware.cors import CORSMiddleware
        import grafo_2.app as _mod
        middleware_types = [m.cls for m in _mod.app.user_middleware]
        assert CORSMiddleware in middleware_types

    def test_routers_registered(self) -> None:
        import grafo_2.app as _mod
        routes = {r.path for r in _mod.app.routes}
        assert "/health" in routes
        assert "/ready" in routes
        assert "/metrics" in routes


# ---------------------------------------------------------------------------
# /health endpoint
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def setup_method(self):
        import grafo_2.app as _mod
        # Swap lifespan so TestClient doesn't try to connect to DB/MCP
        _mod.app.router.lifespan_context = _noop_lifespan
        self.client = TestClient(_mod.app, raise_server_exceptions=True)

    def test_health_returns_200(self) -> None:
        resp = self.client.get("/health")
        assert resp.status_code == 200

    def test_health_body(self) -> None:
        resp = self.client.get("/health")
        assert resp.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# /metrics endpoint
# ---------------------------------------------------------------------------

class TestMetricsEndpoint:
    def setup_method(self):
        import grafo_2.app as _mod
        _mod.app.router.lifespan_context = _noop_lifespan
        self.client = TestClient(_mod.app, raise_server_exceptions=True)

    def test_metrics_returns_200(self) -> None:
        with patch("grafo_2.app.generate_latest", return_value=b"# metrics\n"):
            resp = self.client.get("/metrics")
        assert resp.status_code == 200

    def test_metrics_content_type(self) -> None:
        with patch("grafo_2.app.generate_latest", return_value=b"# metrics\n"), \
             patch("grafo_2.app.CONTENT_TYPE_LATEST", "text/plain"):
            resp = self.client.get("/metrics")
        assert "text/plain" in resp.headers["content-type"]


# ---------------------------------------------------------------------------
# /ready endpoint
# ---------------------------------------------------------------------------

class TestReadyEndpoint:
    def setup_method(self):
        import grafo_2.app as _mod
        _mod.app.router.lifespan_context = _noop_lifespan
        self.client = TestClient(_mod.app, raise_server_exceptions=False)

    def test_ready_all_ok(self) -> None:
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()

        mock_resp = MagicMock()
        mock_resp.status_code = 200

        mock_http_client = AsyncMock()
        mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
        mock_http_client.__aexit__ = AsyncMock(return_value=False)
        mock_http_client.get = AsyncMock(return_value=mock_resp)

        with patch("grafo_2.app.get_settings", return_value=_make_settings()), \
             patch("asyncpg.connect", return_value=mock_conn), \
             patch("httpx.AsyncClient", return_value=mock_http_client):
            resp = self.client.get("/ready")

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ready"
        assert data["checks"]["postgresql"] == "ok"
        assert data["checks"]["mcp_server"] == "ok"

    def test_ready_db_fails_returns_503(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        mock_http_client = AsyncMock()
        mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
        mock_http_client.__aexit__ = AsyncMock(return_value=False)
        mock_http_client.get = AsyncMock(return_value=mock_resp)

        with patch("grafo_2.app.get_settings", return_value=_make_settings()), \
             patch("asyncpg.connect", side_effect=Exception("connection refused")), \
             patch("httpx.AsyncClient", return_value=mock_http_client):
            resp = self.client.get("/ready")

        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert detail["checks"]["postgresql"].startswith("error:")
        assert detail["checks"]["mcp_server"] == "ok"

    def test_ready_mcp_fails_returns_503(self) -> None:
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()

        mock_http_client = AsyncMock()
        mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
        mock_http_client.__aexit__ = AsyncMock(return_value=False)
        mock_http_client.get = AsyncMock(side_effect=Exception("timeout"))

        with patch("grafo_2.app.get_settings", return_value=_make_settings()), \
             patch("asyncpg.connect", return_value=mock_conn), \
             patch("httpx.AsyncClient", return_value=mock_http_client):
            resp = self.client.get("/ready")

        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert detail["checks"]["postgresql"] == "ok"
        assert detail["checks"]["mcp_server"].startswith("error:")

    def test_ready_mcp_non_200_returns_503(self) -> None:
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()

        mock_resp = MagicMock()
        mock_resp.status_code = 503

        mock_http_client = AsyncMock()
        mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
        mock_http_client.__aexit__ = AsyncMock(return_value=False)
        mock_http_client.get = AsyncMock(return_value=mock_resp)

        with patch("grafo_2.app.get_settings", return_value=_make_settings()), \
             patch("asyncpg.connect", return_value=mock_conn), \
             patch("httpx.AsyncClient", return_value=mock_http_client):
            resp = self.client.get("/ready")

        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert "error: 503" in detail["checks"]["mcp_server"]


# ---------------------------------------------------------------------------
# lifespan — happy path (DB + MCP succeed)
# ---------------------------------------------------------------------------

class TestLifespanHappyPath:
    async def test_lifespan_success(self) -> None:
        import grafo_2.app as _mod

        settings = _make_settings()

        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock()

        mock_pool_setup = AsyncMock()
        mock_pool_setup.open = AsyncMock()
        mock_pool_setup.close = AsyncMock()

        mock_saver_setup = AsyncMock()
        mock_saver_setup.setup = AsyncMock()

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock()
        mock_pool.close = AsyncMock()

        mock_saver = MagicMock()
        mock_graph = MagicMock()

        def _pool_factory(**kwargs):
            # First call → setup pool, second call → normal pool
            if not hasattr(_pool_factory, "_called"):
                _pool_factory._called = True
                return mock_pool_setup
            return mock_pool

        with patch("grafo_2.app.get_settings", return_value=settings), \
             patch("grafo_2.app.configure_logging"), \
             patch("grafo_2.app.configure_tracing"), \
             patch("grafo_2.herramientas.mcp_cliente.mcp_client", mock_mcp), \
             patch("psycopg_pool.AsyncConnectionPool", side_effect=_pool_factory), \
             patch("langgraph.checkpoint.postgres.aio.AsyncPostgresSaver", side_effect=[mock_saver_setup, mock_saver]), \
             patch("grafo_2.grafo.compile_graph", return_value=mock_graph), \
             patch("grafo_2.servicios.lanzador.set_graph") as mock_set_graph:

            app = MagicMock()
            gen = _mod.lifespan(app)
            await gen.__aenter__()
            await gen.__aexit__(None, None, None)

        mock_pool.close.assert_awaited_once()


# ---------------------------------------------------------------------------
# lifespan — MCP fails (warning, continues)
# ---------------------------------------------------------------------------

class TestLifespanMcpFails:
    async def test_lifespan_mcp_failure_continues(self) -> None:
        import grafo_2.app as _mod

        settings = _make_settings()

        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock(side_effect=Exception("mcp down"))

        mock_pool_setup = AsyncMock()
        mock_pool_setup.open = AsyncMock()
        mock_pool_setup.close = AsyncMock()

        mock_saver_setup = AsyncMock()
        mock_saver_setup.setup = AsyncMock()

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock()
        mock_pool.close = AsyncMock()

        mock_saver = MagicMock()
        mock_graph = MagicMock()

        _calls = []

        def _pool_factory(**kwargs):
            _calls.append(kwargs)
            return mock_pool_setup if len(_calls) == 1 else mock_pool

        with patch("grafo_2.app.get_settings", return_value=settings), \
             patch("grafo_2.app.configure_logging"), \
             patch("grafo_2.app.configure_tracing"), \
             patch("grafo_2.herramientas.mcp_cliente.mcp_client", mock_mcp), \
             patch("psycopg_pool.AsyncConnectionPool", side_effect=_pool_factory), \
             patch("langgraph.checkpoint.postgres.aio.AsyncPostgresSaver", side_effect=[mock_saver_setup, mock_saver]), \
             patch("grafo_2.grafo.compile_graph", return_value=mock_graph), \
             patch("grafo_2.servicios.lanzador.set_graph"):

            app = MagicMock()
            gen = _mod.lifespan(app)
            # Should not raise even though MCP failed
            await gen.__aenter__()
            await gen.__aexit__(None, None, None)

        # Pool still opened and closed
        mock_pool.close.assert_awaited_once()


# ---------------------------------------------------------------------------
# lifespan — DB fails (yields without checkpointer)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# _on_reconnect_failed callback (line 55)
# ---------------------------------------------------------------------------

class TestOnReconnectFailed:
    async def test_reconnect_failed_callback_logs_error(self) -> None:
        """Drive the _on_reconnect_failed inner function directly."""
        import grafo_2.app as _mod

        settings = _make_settings()
        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock()

        captured_callback = None

        def _pool_factory(**kwargs):
            nonlocal captured_callback
            captured_callback = kwargs.get("reconnect_failed")
            m = AsyncMock()
            m.open = AsyncMock()
            m.close = AsyncMock()
            return m

        mock_saver = AsyncMock()
        mock_saver.setup = AsyncMock()
        mock_graph = MagicMock()

        with patch("grafo_2.app.get_settings", return_value=settings), \
             patch("grafo_2.app.configure_logging"), \
             patch("grafo_2.app.configure_tracing"), \
             patch("grafo_2.herramientas.mcp_cliente.mcp_client", mock_mcp), \
             patch("psycopg_pool.AsyncConnectionPool", side_effect=_pool_factory), \
             patch("langgraph.checkpoint.postgres.aio.AsyncPostgresSaver", return_value=mock_saver), \
             patch("grafo_2.grafo.compile_graph", return_value=mock_graph), \
             patch("grafo_2.servicios.lanzador.set_graph"), \
             patch("grafo_2.app.logger") as mock_logger:

            gen = _mod.lifespan(MagicMock())
            await gen.__aenter__()
            # Invoke the captured reconnect callback
            if captured_callback is not None:
                captured_callback(RuntimeError("pool died"))
                mock_logger.error.assert_called()
            await gen.__aexit__(None, None, None)


class TestLifespanDbFails:
    async def test_lifespan_db_failure_yields(self) -> None:
        import grafo_2.app as _mod

        settings = _make_settings()

        mock_mcp = AsyncMock()
        mock_mcp.initialize = AsyncMock()

        with patch("grafo_2.app.get_settings", return_value=settings), \
             patch("grafo_2.app.configure_logging"), \
             patch("grafo_2.app.configure_tracing"), \
             patch("grafo_2.herramientas.mcp_cliente.mcp_client", mock_mcp), \
             patch("psycopg_pool.AsyncConnectionPool", side_effect=Exception("db error")):

            app = MagicMock()
            gen = _mod.lifespan(app)
            # Must not raise — the except block yields
            await gen.__aenter__()
            await gen.__aexit__(None, None, None)
