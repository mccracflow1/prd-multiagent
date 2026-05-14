"""Tests unitarios para grafo_0.app (create_app, lifespan, endpoints)."""
from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@asynccontextmanager
async def _noop_lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan stub that does nothing — avoids DB/MCP connection in tests."""
    yield


def _make_client_no_lifespan() -> TestClient:
    """Creates a TestClient with a no-op lifespan (no DB/MCP)."""
    from grafo_0.app import create_app

    app = create_app()
    # Override the lifespan so TestClient doesn't connect to external services
    app.router.lifespan_context = _noop_lifespan  # type: ignore[assignment]
    return TestClient(app, raise_server_exceptions=True)


# ---------------------------------------------------------------------------
# create_app — structure
# ---------------------------------------------------------------------------


def test_create_app_retorna_fastapi_instance() -> None:
    from grafo_0.app import create_app

    app = create_app()
    assert app is not None
    assert app.title == "Grafo 0 — Diagnóstico y Comprensión"


def test_create_app_tiene_version_correcta() -> None:
    from grafo_0.app import create_app

    app = create_app()
    assert app.version == "1.0.0"


# ---------------------------------------------------------------------------
# Endpoints — sin lifespan real
# ---------------------------------------------------------------------------


def test_health_endpoint_retorna_ok() -> None:
    with _make_client_no_lifespan() as client:
        resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_metrics_endpoint_retorna_prometheus_text() -> None:
    with _make_client_no_lifespan() as client:
        resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]


# ---------------------------------------------------------------------------
# lifespan — paths de éxito y fallo (testeados directamente, no via HTTP)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_lifespan_mcp_fallo_continua() -> None:
    """Si MCP falla al inicializar, el servicio igualmente arranca."""
    from grafo_0.app import lifespan

    with (
        patch("grafo_0.app.configure_logging"),
        patch("grafo_0.app.configure_tracing"),
        patch("grafo_0.app.get_settings") as mock_settings,
        patch("grafo_0.herramientas.mcp_cliente.mcp_client") as mock_mcp,
    ):
        settings = MagicMock()
        settings.log_level = "INFO"
        settings.log_format = "console"
        settings.otel_exporter_otlp_endpoint = ""
        settings.mcp_server_url = "http://mcp:8001"
        settings.database_url = "postgresql://x:y@localhost/z"
        settings.db_pool_size = 2
        mock_settings.return_value = settings
        mock_mcp.initialize = AsyncMock(side_effect=ConnectionError("MCP down"))

        app = FastAPI()
        started = False
        async with lifespan(app):
            started = True

    assert started


@pytest.mark.asyncio
async def test_lifespan_db_fallo_arranca_sin_checkpointer() -> None:
    """Si DB falla, el servicio arranca en modo degradado (sin checkpointer)."""
    from grafo_0.app import lifespan

    # Mock pool so open() raises immediately — triggers the except branch in lifespan
    mock_pool = MagicMock()
    mock_pool.open = AsyncMock(side_effect=OSError("connection refused"))
    mock_pool_cls = MagicMock(return_value=mock_pool)

    with (
        patch("grafo_0.app.configure_logging"),
        patch("grafo_0.app.configure_tracing"),
        patch("grafo_0.app.get_settings") as mock_settings,
        patch("grafo_0.herramientas.mcp_cliente.mcp_client") as mock_mcp,
        patch("psycopg_pool.AsyncConnectionPool", mock_pool_cls),
    ):
        settings = MagicMock()
        settings.log_level = "INFO"
        settings.log_format = "console"
        settings.otel_exporter_otlp_endpoint = ""
        settings.mcp_server_url = "http://mcp:8001"
        settings.database_url = "postgresql://x:y@localhost/z"
        settings.db_pool_size = 2
        mock_settings.return_value = settings
        mock_mcp.initialize = AsyncMock()

        app = FastAPI()
        started = False
        async with lifespan(app):
            started = True

    assert started
