"""Unit tests for grafo_0.nodos.terminar_sin_artefactos."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.terminar_sin_artefactos import terminar_sin_artefactos


@pytest.mark.asyncio
async def test_terminar_sin_artefactos_abandono_motivo():
    estado = {
        "feature_id": "feat-1",
        "_respuesta_contenido_invalido": {"tipo": "ABANDONO"},
    }
    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()
    mock_ws.close_feature_connections = AsyncMock()

    with (
        patch("grafo_0.nodos.terminar_sin_artefactos.build_evento", return_value=MagicMock()) as mock_build,
        patch("grafo_0.nodos.terminar_sin_artefactos.ws_manager", mock_ws),
        patch("grafo_0.nodos.terminar_sin_artefactos.payload_grafo_terminado_sin_artefactos", return_value={}) as mock_payload,
    ):
        result = await terminar_sin_artefactos(estado)

    assert result == {"fase_actual": "TERMINADO_SIN_ARTEFACTOS"}
    mock_payload.assert_called_once_with(motivo="ABANDONO_PO")
    mock_ws.broadcast.assert_awaited_once()
    mock_ws.close_feature_connections.assert_awaited_once_with("feat-1", code=1000)


@pytest.mark.asyncio
async def test_terminar_sin_artefactos_limite_reformulaciones():
    estado = {
        "feature_id": "feat-1",
        "intentos_contenido_invalido": 3,
        "_respuesta_contenido_invalido": {},
    }
    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()
    mock_ws.close_feature_connections = AsyncMock()

    with (
        patch("grafo_0.nodos.terminar_sin_artefactos.build_evento", return_value=MagicMock()),
        patch("grafo_0.nodos.terminar_sin_artefactos.ws_manager", mock_ws),
        patch("grafo_0.nodos.terminar_sin_artefactos.payload_grafo_terminado_sin_artefactos", return_value={}) as mock_payload,
    ):
        result = await terminar_sin_artefactos(estado)

    assert result == {"fase_actual": "TERMINADO_SIN_ARTEFACTOS"}
    mock_payload.assert_called_once_with(motivo="LIMITE_REFORMULACIONES")
