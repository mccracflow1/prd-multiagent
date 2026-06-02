"""Tests unitarios para grafo_0.routers.websocket."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from grafo_0.routers.websocket import router

_FEATURE_ID = "feature-abc-123"


@pytest.fixture
def app() -> FastAPI:
    a = FastAPI()
    a.include_router(router)
    return a


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


# ---------------------------------------------------------------------------
# Happy path: conexión y desconexión limpia
# ---------------------------------------------------------------------------


def test_websocket_acepta_conexion(client: TestClient) -> None:
    """El endpoint WS acepta la conexión y llama a ws_manager.connect."""
    with (
        patch("grafo_0.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
        patch("grafo_0.routers.websocket.ws_manager") as mock_ws,
    ):
        mock_ws.connect = AsyncMock()
        mock_ws.disconnect = AsyncMock()

        with client.websocket_connect(f"/ws/features/{_FEATURE_ID}") as ws:
            pass  # conexión establecida y luego cerrada por el cliente

    mock_ws.connect.assert_called_once()
    mock_ws.disconnect.assert_called_once()


def test_websocket_llama_leer_interrupt_activo(client: TestClient) -> None:
    """FR-023: se llama leer_interrupt_activo antes de registrar el socket."""
    with (
        patch("grafo_0.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None) as mock_leer,
        patch("grafo_0.routers.websocket.ws_manager") as mock_ws,
    ):
        mock_ws.connect = AsyncMock()
        mock_ws.disconnect = AsyncMock()

        with client.websocket_connect(f"/ws/features/{_FEATURE_ID}"):
            pass

    mock_leer.assert_called_once_with(_FEATURE_ID)


def test_websocket_pasa_interrupt_activo_al_manager(client: TestClient) -> None:
    """FR-023: el interrupt activo se pasa a ws_manager.connect."""
    mock_interrupt = {"interrupt_id": "test-id", "tipo": "DIAGNOSTICO_REVISION"}

    with (
        patch("grafo_0.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=mock_interrupt),
        patch("grafo_0.routers.websocket.ws_manager") as mock_ws,
    ):
        mock_ws.connect = AsyncMock()
        mock_ws.disconnect = AsyncMock()

        with client.websocket_connect(f"/ws/features/{_FEATURE_ID}"):
            pass

    # connect llamado con el interrupt activo
    args = mock_ws.connect.call_args[0]
    assert args[0] == _FEATURE_ID
    assert args[2] == mock_interrupt


def test_websocket_error_leer_interrupt_no_bloquea(client: TestClient) -> None:
    """Si leer_interrupt_activo falla, la conexión igualmente se establece."""
    with (
        patch("grafo_0.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, side_effect=Exception("MCP down")),
        patch("grafo_0.routers.websocket.ws_manager") as mock_ws,
    ):
        mock_ws.connect = AsyncMock()
        mock_ws.disconnect = AsyncMock()

        # No debe lanzar excepción
        with client.websocket_connect(f"/ws/features/{_FEATURE_ID}"):
            pass

    # connect igualmente se llama con interrupt_activo=None
    args = mock_ws.connect.call_args[0]
    assert args[2] is None


def test_websocket_desconecta_en_finally(client: TestClient) -> None:
    """ws_manager.disconnect se llama en el bloque finally."""
    with (
        patch("grafo_0.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
        patch("grafo_0.routers.websocket.ws_manager") as mock_ws,
    ):
        mock_ws.connect = AsyncMock()
        mock_ws.disconnect = AsyncMock()

        with client.websocket_connect(f"/ws/features/{_FEATURE_ID}"):
            pass

    mock_ws.disconnect.assert_called_once()
