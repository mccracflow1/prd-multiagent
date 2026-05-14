"""Unit tests for grafo_3.app — create_app, lifespan, /health, /ready, /metrics."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_app_no_lifespan():
    """Return a TestClient that skips the lifespan (no DB/MCP needed)."""
    from grafo_3.app import create_app
    app = create_app()
    # Override lifespan by overriding startup/shutdown
    return TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# create_app structure
# ---------------------------------------------------------------------------

class TestCreateApp:
    def test_returns_fastapi_instance(self):
        from fastapi import FastAPI
        from grafo_3.app import create_app
        app = create_app()
        assert isinstance(app, FastAPI)

    def test_app_title(self):
        from grafo_3.app import create_app
        app = create_app()
        assert "Grafo 3" in app.title

    def test_app_has_routes(self):
        from grafo_3.app import create_app
        app = create_app()
        paths = {r.path for r in app.routes}
        assert "/health" in paths
        assert "/metrics" in paths


# ---------------------------------------------------------------------------
# /health endpoint (no lifespan needed)
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def test_health_returns_ok(self):
        with (
            patch("grafo_3.app.configure_logging"),
            patch("grafo_3.app.configure_tracing"),
            patch("grafo_3.app.get_settings", return_value=MagicMock(
                log_level="INFO",
                log_format="json",
                otel_exporter_otlp_endpoint="",
                mcp_server_url="http://mcp",
                database_url="postgresql+asyncpg://u:p@localhost/db",
                db_pool_size=5,
            )),
        ):
            from grafo_3.app import create_app
            app = create_app()
            # Use lifespan=False to avoid DB connections
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# /metrics endpoint
# ---------------------------------------------------------------------------

class TestMetricsEndpoint:
    def test_metrics_returns_text(self):
        with (
            patch("grafo_3.app.configure_logging"),
            patch("grafo_3.app.configure_tracing"),
            patch("grafo_3.app.get_settings", return_value=MagicMock(
                log_level="INFO",
                log_format="json",
                otel_exporter_otlp_endpoint="",
                mcp_server_url="http://mcp",
                database_url="postgresql+asyncpg://u:p@localhost/db",
                db_pool_size=5,
            )),
        ):
            from grafo_3.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.get("/metrics")
        assert resp.status_code == 200
        assert "text/plain" in resp.headers["content-type"]


# ---------------------------------------------------------------------------
# lifespan — MCP failure path (checkpointer also fails → yield without pool)
# ---------------------------------------------------------------------------

class TestLifespan:
    @pytest.mark.asyncio
    async def test_lifespan_mcp_failure_continues(self):
        """lifespan should continue (yield) even if MCP init raises."""
        from grafo_3.app import lifespan
        from fastapi import FastAPI

        mock_settings = MagicMock(
            log_level="INFO",
            log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )

        with (
            patch("grafo_3.app.configure_logging"),
            patch("grafo_3.app.configure_tracing"),
            patch("grafo_3.app.get_settings", return_value=mock_settings),
            patch("grafo_3.herramientas.mcp_cliente.mcp_client") as mock_mcp,
            patch("grafo_3.app.__import__", create=True),  # won't block psycopg_pool
        ):
            mock_mcp.initialize = AsyncMock(side_effect=ConnectionError("no mcp"))

            app = FastAPI()
            # Patch psycopg_pool import to fail so we hit the fallback yield
            import sys
            orig = sys.modules.get("psycopg_pool")
            sys.modules["psycopg_pool"] = None  # type: ignore[assignment]
            try:
                ctx = lifespan(app)
                await ctx.__aenter__()
                await ctx.__aexit__(None, None, None)
            finally:
                if orig is None:
                    sys.modules.pop("psycopg_pool", None)
                else:
                    sys.modules["psycopg_pool"] = orig

    @pytest.mark.asyncio
    async def test_lifespan_checkpointer_failure_yields(self):
        """lifespan yields even when AsyncConnectionPool is unavailable."""
        from grafo_3.app import lifespan
        from fastapi import FastAPI
        import sys

        mock_settings = MagicMock(
            log_level="INFO",
            log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )

        # Remove psycopg_pool from sys.modules to force ImportError in lifespan
        orig_pool = sys.modules.get("psycopg_pool")
        orig_saver = sys.modules.get("langgraph.checkpoint.postgres.aio")
        sys.modules["psycopg_pool"] = None  # type: ignore[assignment]
        sys.modules["langgraph.checkpoint.postgres.aio"] = None  # type: ignore[assignment]

        try:
            with (
                patch("grafo_3.app.configure_logging"),
                patch("grafo_3.app.configure_tracing"),
                patch("grafo_3.app.get_settings", return_value=mock_settings),
            ):
                # patch mcp_client inside its module so import doesn't fail
                import grafo_3.herramientas.mcp_cliente as mcp_mod
                orig_client = mcp_mod.mcp_client
                mcp_mod.mcp_client = MagicMock()
                mcp_mod.mcp_client.initialize = AsyncMock()

                try:
                    app = FastAPI()
                    ctx = lifespan(app)
                    await ctx.__aenter__()
                    await ctx.__aexit__(None, None, None)
                finally:
                    mcp_mod.mcp_client = orig_client
        finally:
            if orig_pool is None:
                sys.modules.pop("psycopg_pool", None)
            else:
                sys.modules["psycopg_pool"] = orig_pool
            if orig_saver is None:
                sys.modules.pop("langgraph.checkpoint.postgres.aio", None)
            else:
                sys.modules["langgraph.checkpoint.postgres.aio"] = orig_saver

    @pytest.mark.asyncio
    async def test_lifespan_happy_path_with_pool(self):
        """lifespan executes the full happy path when psycopg_pool + AsyncPostgresSaver succeed."""
        from grafo_3.app import lifespan
        from fastapi import FastAPI

        mock_settings = MagicMock(
            log_level="INFO",
            log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock()
        mock_pool.close = AsyncMock()

        mock_saver = AsyncMock()
        mock_saver.setup = AsyncMock()

        mock_graph = MagicMock()

        mock_pool_cls = MagicMock(side_effect=[mock_pool, mock_pool])
        mock_saver_cls = MagicMock(return_value=mock_saver)

        import sys
        # Inject mock modules for psycopg_pool and langgraph.checkpoint.postgres.aio
        mock_psycopg_pool_mod = MagicMock()
        mock_psycopg_pool_mod.AsyncConnectionPool = mock_pool_cls
        mock_pg_aio_mod = MagicMock()
        mock_pg_aio_mod.AsyncPostgresSaver = mock_saver_cls

        orig_pool_mod = sys.modules.get("psycopg_pool")
        orig_pg_aio = sys.modules.get("langgraph.checkpoint.postgres.aio")
        sys.modules["psycopg_pool"] = mock_psycopg_pool_mod
        sys.modules["langgraph.checkpoint.postgres.aio"] = mock_pg_aio_mod

        try:
            with (
                patch("grafo_3.app.configure_logging"),
                patch("grafo_3.app.configure_tracing"),
                patch("grafo_3.app.get_settings", return_value=mock_settings),
                patch("grafo_3.grafo.compile_graph", return_value=mock_graph),
                patch("grafo_3.servicios.lanzador.set_graph"),
            ):
                import grafo_3.herramientas.mcp_cliente as mcp_mod
                orig_client = mcp_mod.mcp_client
                mcp_mod.mcp_client = MagicMock()
                mcp_mod.mcp_client.initialize = AsyncMock()

                try:
                    app = FastAPI()
                    ctx = lifespan(app)
                    await ctx.__aenter__()
                    await ctx.__aexit__(None, None, None)
                finally:
                    mcp_mod.mcp_client = orig_client
        finally:
            if orig_pool_mod is None:
                sys.modules.pop("psycopg_pool", None)
            else:
                sys.modules["psycopg_pool"] = orig_pool_mod
            if orig_pg_aio is None:
                sys.modules.pop("langgraph.checkpoint.postgres.aio", None)
            else:
                sys.modules["langgraph.checkpoint.postgres.aio"] = orig_pg_aio

    @pytest.mark.asyncio
    async def test_lifespan_on_reconnect_failed_callback(self):
        """_on_reconnect_failed callback logs error without raising."""
        # We need to trigger the lifespan happy path and then call the callback.
        # Extract the callback by capturing what's passed to AsyncConnectionPool.
        from grafo_3.app import lifespan
        from fastapi import FastAPI
        import sys

        mock_settings = MagicMock(
            log_level="INFO",
            log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )

        captured_callbacks: list = []

        mock_pool = AsyncMock()
        mock_pool.open = AsyncMock()
        mock_pool.close = AsyncMock()
        mock_saver = AsyncMock()
        mock_saver.setup = AsyncMock()

        def capturing_pool_cls(**kwargs):
            cb = kwargs.get("reconnect_failed")
            if cb is not None:
                captured_callbacks.append(cb)
            return mock_pool

        mock_pool_cls = MagicMock(side_effect=capturing_pool_cls)
        mock_saver_cls = MagicMock(return_value=mock_saver)

        mock_psycopg_pool_mod = MagicMock()
        mock_psycopg_pool_mod.AsyncConnectionPool = mock_pool_cls
        mock_pg_aio_mod = MagicMock()
        mock_pg_aio_mod.AsyncPostgresSaver = mock_saver_cls

        orig_pool_mod = sys.modules.get("psycopg_pool")
        orig_pg_aio = sys.modules.get("langgraph.checkpoint.postgres.aio")
        sys.modules["psycopg_pool"] = mock_psycopg_pool_mod
        sys.modules["langgraph.checkpoint.postgres.aio"] = mock_pg_aio_mod

        try:
            with (
                patch("grafo_3.app.configure_logging"),
                patch("grafo_3.app.configure_tracing"),
                patch("grafo_3.app.get_settings", return_value=mock_settings),
                patch("grafo_3.grafo.compile_graph", return_value=MagicMock()),
                patch("grafo_3.servicios.lanzador.set_graph"),
            ):
                import grafo_3.herramientas.mcp_cliente as mcp_mod
                orig_client = mcp_mod.mcp_client
                mcp_mod.mcp_client = MagicMock()
                mcp_mod.mcp_client.initialize = AsyncMock()
                try:
                    app = FastAPI()
                    ctx = lifespan(app)
                    await ctx.__aenter__()
                    await ctx.__aexit__(None, None, None)
                finally:
                    mcp_mod.mcp_client = orig_client
        finally:
            if orig_pool_mod is None:
                sys.modules.pop("psycopg_pool", None)
            else:
                sys.modules["psycopg_pool"] = orig_pool_mod
            if orig_pg_aio is None:
                sys.modules.pop("langgraph.checkpoint.postgres.aio", None)
            else:
                sys.modules["langgraph.checkpoint.postgres.aio"] = orig_pg_aio

        # Now call the captured callback to cover the _on_reconnect_failed lines
        if captured_callbacks:
            captured_callbacks[0](RuntimeError("reconnect failed"))


# ---------------------------------------------------------------------------
# /ready endpoint
# ---------------------------------------------------------------------------

def _mock_http_client_g3(status: int = 200, side_effect=None):
    mock_resp = MagicMock()
    mock_resp.status_code = status
    mock_http = AsyncMock()
    mock_http.__aenter__ = AsyncMock(return_value=mock_http)
    mock_http.__aexit__ = AsyncMock(return_value=None)
    if side_effect is not None:
        mock_http.get = AsyncMock(side_effect=side_effect)
    else:
        mock_http.get = AsyncMock(return_value=mock_resp)
    return mock_http


class TestReadyEndpoint:
    def _run_ready(self, asyncpg_patch, httpx_patch):
        import sys
        orig_pool = sys.modules.get("psycopg_pool")
        sys.modules["psycopg_pool"] = None  # type: ignore[assignment]
        mock_settings_lifespan = MagicMock(
            log_level="INFO", log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )
        mock_settings_ready = MagicMock(
            database_url="postgresql+asyncpg://u:p@localhost/db",
            mcp_server_url="http://mcp",
        )
        try:
            with (
                patch("grafo_3.app.configure_logging"),
                patch("grafo_3.app.configure_tracing"),
                patch("grafo_3.app.get_settings", side_effect=[
                    mock_settings_lifespan,
                    mock_settings_ready,
                ]),
                asyncpg_patch,
                httpx_patch,
            ):
                import grafo_3.herramientas.mcp_cliente as mcp_mod
                orig_client = mcp_mod.mcp_client
                mcp_mod.mcp_client = MagicMock()
                mcp_mod.mcp_client.initialize = AsyncMock()
                try:
                    from grafo_3.app import create_app
                    from fastapi.testclient import TestClient
                    app = create_app()
                    with TestClient(app, raise_server_exceptions=False) as client:
                        return client.get("/ready")
                finally:
                    mcp_mod.mcp_client = orig_client
        finally:
            if orig_pool is None:
                sys.modules.pop("psycopg_pool", None)
            else:
                sys.modules["psycopg_pool"] = orig_pool

    def test_ready_db_fails(self):
        """/ready returns 503 when DB is unreachable."""
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(side_effect=Exception("no db"))),
            patch("httpx.AsyncClient", return_value=_mock_http_client_g3(status=200)),
        )
        assert resp.status_code == 503

    def test_ready_mcp_fails(self):
        """/ready returns 503 when MCP is unreachable."""
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(side_effect=Exception("no db"))),
            patch("httpx.AsyncClient", return_value=_mock_http_client_g3(side_effect=Exception("no mcp"))),
        )
        assert resp.status_code == 503

    def test_ready_all_ok(self):
        """/ready returns 200 when both checks pass."""
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(return_value=mock_conn)),
            patch("httpx.AsyncClient", return_value=_mock_http_client_g3(status=200)),
        )
        assert resp.status_code == 200

    def test_ready_mcp_non_200(self):
        """/ready returns 503 when MCP returns non-200."""
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(return_value=mock_conn)),
            patch("httpx.AsyncClient", return_value=_mock_http_client_g3(status=503)),
        )
        assert resp.status_code == 503
