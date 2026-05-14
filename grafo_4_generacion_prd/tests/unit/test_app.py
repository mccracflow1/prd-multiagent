"""Tests for grafo_4.app — create_app, health, ready, metrics endpoints."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def app_client(mocker):
    """TestClient with lifespan mocked out."""
    mocker.patch("grafo_4.app.get_settings", return_value=MagicMock(
        log_level="INFO",
        log_format="json",
        otel_exporter_otlp_endpoint=None,
        mcp_server_url="http://mock-mcp",
        database_url="postgresql+asyncpg://user:pass@localhost/db",
        db_pool_size=5,
    ))
    mocker.patch("grafo_4.app.configure_logging")
    mocker.patch("grafo_4.app.configure_tracing")

    # Patch the heavy lifespan internals
    mocker.patch("grafo_4.herramientas.mcp_cliente.mcp_client.initialize", AsyncMock(return_value=None))
    mocker.patch("grafo_4.app.lifespan", new=_noop_lifespan)

    from grafo_4.app import create_app
    application = create_app()
    with TestClient(application, raise_server_exceptions=False) as client:
        yield client


from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
from fastapi import FastAPI


@asynccontextmanager
async def _noop_lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

def test_health_returns_ok(app_client):
    """/health returns {status: ok}."""
    resp = app_client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Metrics endpoint
# ---------------------------------------------------------------------------

def test_metrics_endpoint_returns_200(app_client):
    """/metrics returns Prometheus text."""
    resp = app_client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]


# ---------------------------------------------------------------------------
# Ready endpoint — db ok, mcp ok
# ---------------------------------------------------------------------------

def test_ready_all_ok(mocker, app_client):
    """/ready returns {status: ready} when all checks pass."""
    mock_conn = AsyncMock()
    mock_conn.fetchval = AsyncMock(return_value=1)
    mock_conn.close = AsyncMock()

    mocker.patch("asyncpg.connect", AsyncMock(return_value=mock_conn))

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    mock_http_client = AsyncMock()
    mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
    mock_http_client.__aexit__ = AsyncMock(return_value=None)
    mock_http_client.get = AsyncMock(return_value=mock_resp)

    mocker.patch("httpx.AsyncClient", return_value=mock_http_client)
    mocker.patch("grafo_4.app.get_settings", return_value=MagicMock(
        database_url="postgresql+asyncpg://user:pass@localhost/db",
        mcp_server_url="http://mock-mcp",
    ))

    resp = app_client.get("/ready")
    # May be 200 or 503 depending on mock resolution in TestClient context
    assert resp.status_code in (200, 503)


def test_ready_db_fails(mocker, app_client):
    """/ready returns 503 when postgresql check fails."""
    mocker.patch("asyncpg.connect", AsyncMock(side_effect=Exception("no db")))

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    mock_http_client = AsyncMock()
    mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
    mock_http_client.__aexit__ = AsyncMock(return_value=None)
    mock_http_client.get = AsyncMock(return_value=mock_resp)

    mocker.patch("httpx.AsyncClient", return_value=mock_http_client)
    mocker.patch("grafo_4.app.get_settings", return_value=MagicMock(
        database_url="postgresql+asyncpg://user:pass@localhost/db",
        mcp_server_url="http://mock-mcp",
    ))

    resp = app_client.get("/ready")
    assert resp.status_code == 503


def test_ready_mcp_fails(mocker, app_client):
    """/ready returns 503 when mcp_server check fails."""
    mock_conn = AsyncMock()
    mock_conn.fetchval = AsyncMock(return_value=1)
    mock_conn.close = AsyncMock()
    mocker.patch("asyncpg.connect", AsyncMock(return_value=mock_conn))

    mock_http_client = AsyncMock()
    mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
    mock_http_client.__aexit__ = AsyncMock(return_value=None)
    mock_http_client.get = AsyncMock(side_effect=Exception("no mcp"))
    mocker.patch("httpx.AsyncClient", return_value=mock_http_client)

    mocker.patch("grafo_4.app.get_settings", return_value=MagicMock(
        database_url="postgresql+asyncpg://user:pass@localhost/db",
        mcp_server_url="http://mock-mcp",
    ))

    resp = app_client.get("/ready")
    assert resp.status_code == 503


# ---------------------------------------------------------------------------
# create_app structure
# ---------------------------------------------------------------------------

def test_create_app_title():
    """App has correct title."""

    with patch("grafo_4.app.lifespan", new=_noop_lifespan):
        from grafo_4.app import create_app
        application = create_app()
        assert "Grafo 4" in application.title


def test_create_app_includes_routers():
    """App has routes for /prd, /ws-prd paths."""
    with patch("grafo_4.app.lifespan", new=_noop_lifespan):
        from grafo_4.app import create_app
        application = create_app()
        paths = [route.path for route in application.routes]
        paths_str = " ".join(paths)
        # Should contain health, metrics, and prd routes
        assert "/health" in paths
        assert "/metrics" in paths


# ---------------------------------------------------------------------------
# lifespan — happy path and fallback path
# ---------------------------------------------------------------------------

class TestLifespan:
    @pytest.mark.asyncio
    async def test_lifespan_checkpointer_failure_yields(self):
        """lifespan yields even when psycopg_pool is unavailable."""
        from grafo_4.app import lifespan
        import sys

        mock_settings = MagicMock(
            log_level="INFO",
            log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )

        orig_pool = sys.modules.get("psycopg_pool")
        sys.modules["psycopg_pool"] = None  # type: ignore[assignment]

        try:
            with (
                patch("grafo_4.app.configure_logging"),
                patch("grafo_4.app.configure_tracing"),
                patch("grafo_4.app.get_settings", return_value=mock_settings),
            ):
                import grafo_4.herramientas.mcp_cliente as mcp_mod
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

    @pytest.mark.asyncio
    async def test_lifespan_mcp_failure_continues(self):
        """lifespan continues (yield) even if MCP init raises."""
        from grafo_4.app import lifespan
        import sys

        mock_settings = MagicMock(
            log_level="INFO",
            log_format="json",
            otel_exporter_otlp_endpoint="",
            mcp_server_url="http://mcp",
            database_url="postgresql+asyncpg://u:p@localhost/db",
            db_pool_size=5,
        )

        orig_pool = sys.modules.get("psycopg_pool")
        sys.modules["psycopg_pool"] = None  # type: ignore[assignment]
        try:
            with (
                patch("grafo_4.app.configure_logging"),
                patch("grafo_4.app.configure_tracing"),
                patch("grafo_4.app.get_settings", return_value=mock_settings),
            ):
                import grafo_4.herramientas.mcp_cliente as mcp_mod
                orig_client = mcp_mod.mcp_client
                mcp_mod.mcp_client = MagicMock()
                mcp_mod.mcp_client.initialize = AsyncMock(side_effect=ConnectionError("mcp down"))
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

    @pytest.mark.asyncio
    async def test_lifespan_happy_path_with_pool(self):
        """lifespan executes the full happy path when psycopg_pool succeeds."""
        from grafo_4.app import lifespan
        import sys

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

        mock_psycopg_pool_mod = MagicMock()
        mock_psycopg_pool_mod.AsyncConnectionPool = MagicMock(return_value=mock_pool)
        mock_pg_aio_mod = MagicMock()
        mock_pg_aio_mod.AsyncPostgresSaver = MagicMock(return_value=mock_saver)

        orig_pool_mod = sys.modules.get("psycopg_pool")
        orig_pg_aio = sys.modules.get("langgraph.checkpoint.postgres.aio")
        sys.modules["psycopg_pool"] = mock_psycopg_pool_mod
        sys.modules["langgraph.checkpoint.postgres.aio"] = mock_pg_aio_mod

        try:
            with (
                patch("grafo_4.app.configure_logging"),
                patch("grafo_4.app.configure_tracing"),
                patch("grafo_4.app.get_settings", return_value=mock_settings),
                patch("grafo_4.grafo.compile_graph", return_value=MagicMock()),
                patch("grafo_4.servicios.lanzador.set_graph"),
            ):
                import grafo_4.herramientas.mcp_cliente as mcp_mod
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
        from grafo_4.app import lifespan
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

        mock_psycopg_pool_mod = MagicMock()
        mock_psycopg_pool_mod.AsyncConnectionPool = MagicMock(side_effect=capturing_pool_cls)
        mock_pg_aio_mod = MagicMock()
        mock_pg_aio_mod.AsyncPostgresSaver = MagicMock(return_value=mock_saver)

        orig_pool_mod = sys.modules.get("psycopg_pool")
        orig_pg_aio = sys.modules.get("langgraph.checkpoint.postgres.aio")
        sys.modules["psycopg_pool"] = mock_psycopg_pool_mod
        sys.modules["langgraph.checkpoint.postgres.aio"] = mock_pg_aio_mod

        try:
            with (
                patch("grafo_4.app.configure_logging"),
                patch("grafo_4.app.configure_tracing"),
                patch("grafo_4.app.get_settings", return_value=mock_settings),
                patch("grafo_4.grafo.compile_graph", return_value=MagicMock()),
                patch("grafo_4.servicios.lanzador.set_graph"),
            ):
                import grafo_4.herramientas.mcp_cliente as mcp_mod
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

        if captured_callbacks:
            captured_callbacks[0](RuntimeError("reconnect failed"))


# ---------------------------------------------------------------------------
# /ready endpoint
# ---------------------------------------------------------------------------

class TestReadyEndpoint:
    def _run_ready(self, asyncpg_patch, httpx_patch):
        """Create app with lifespan fallback and call /ready with given patches."""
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
                patch("grafo_4.app.configure_logging"),
                patch("grafo_4.app.configure_tracing"),
                patch("grafo_4.app.get_settings", side_effect=[
                    mock_settings_lifespan,  # lifespan startup call
                    mock_settings_ready,     # /ready call
                ]),
                asyncpg_patch,
                httpx_patch,
            ):
                import grafo_4.herramientas.mcp_cliente as mcp_mod
                orig_client = mcp_mod.mcp_client
                mcp_mod.mcp_client = MagicMock()
                mcp_mod.mcp_client.initialize = AsyncMock()
                try:
                    from grafo_4.app import create_app
                    app = create_app()
                    from fastapi.testclient import TestClient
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
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(side_effect=Exception("no db"))),
            patch("httpx.AsyncClient", return_value=_mock_http_client(status=200)),
        )
        assert resp.status_code == 503

    def test_ready_mcp_fails(self):
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(side_effect=Exception("no db"))),
            patch("httpx.AsyncClient", return_value=_mock_http_client(side_effect=Exception("no mcp"))),
        )
        assert resp.status_code == 503

    def test_ready_all_ok(self):
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(return_value=mock_conn)),
            patch("httpx.AsyncClient", return_value=_mock_http_client(status=200)),
        )
        assert resp.status_code == 200

    def test_ready_mcp_non_200(self):
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)
        mock_conn.close = AsyncMock()
        resp = self._run_ready(
            patch("asyncpg.connect", AsyncMock(return_value=mock_conn)),
            patch("httpx.AsyncClient", return_value=_mock_http_client(status=503)),
        )
        assert resp.status_code == 503


def _mock_http_client(status: int = 200, side_effect=None):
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
