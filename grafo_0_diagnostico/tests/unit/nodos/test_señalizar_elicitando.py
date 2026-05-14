"""Unit tests for grafo_0.nodos.señalizar_elicitando."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.señalizar_elicitando import señalizar_elicitando


@pytest.mark.asyncio
async def test_señalizar_elicitando_basic_flow():
    estado = {
        "feature_id": "feat-1",
        "titulo_idea": "Mi idea",
        "descripcion_idea": "Desc",
    }
    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()
    mock_ws.close_feature_connections = AsyncMock()

    with (
        patch("grafo_0.nodos.señalizar_elicitando.cliente_interno") as mock_ci,
        patch("grafo_0.nodos.señalizar_elicitando.build_evento", return_value=MagicMock()),
        patch("grafo_0.nodos.señalizar_elicitando.ws_manager", mock_ws),
        patch("grafo_0.nodos.señalizar_elicitando.payload_grafo_completado", return_value={}),
    ):
        mock_ci.señalizar_estado_elicitando = AsyncMock()
        mock_ci.actualizar_idea_feature = AsyncMock()
        result = await señalizar_elicitando(estado)

    assert result == {"fase_actual": "COMPLETADO"}
    mock_ci.señalizar_estado_elicitando.assert_awaited_once_with("feat-1")
    mock_ci.actualizar_idea_feature.assert_not_called()
    mock_ws.broadcast.assert_awaited_once()
    mock_ws.close_feature_connections.assert_awaited_once_with("feat-1")


@pytest.mark.asyncio
async def test_señalizar_elicitando_propagates_updated_idea_fr020():
    estado = {
        "feature_id": "feat-1",
        "titulo_idea": "Título original",
        "descripcion_idea": "Desc original",
        "titulo_idea_actualizado": "Título nuevo",
        "descripcion_idea_actualizada": "Desc nueva",
    }
    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()
    mock_ws.close_feature_connections = AsyncMock()

    with (
        patch("grafo_0.nodos.señalizar_elicitando.cliente_interno") as mock_ci,
        patch("grafo_0.nodos.señalizar_elicitando.build_evento", return_value=MagicMock()),
        patch("grafo_0.nodos.señalizar_elicitando.ws_manager", mock_ws),
        patch("grafo_0.nodos.señalizar_elicitando.payload_grafo_completado", return_value={}),
    ):
        mock_ci.señalizar_estado_elicitando = AsyncMock()
        mock_ci.actualizar_idea_feature = AsyncMock()
        await señalizar_elicitando(estado)

    mock_ci.actualizar_idea_feature.assert_awaited_once_with("feat-1", "Título nuevo", "Desc nueva")
    mock_ci.señalizar_estado_elicitando.assert_awaited_once()
