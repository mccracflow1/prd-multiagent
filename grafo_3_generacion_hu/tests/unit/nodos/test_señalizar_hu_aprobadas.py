"""Unit tests for grafo_3.nodos.señalizar_hu_aprobadas."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "ronda_actual": 2,
        "hus_generadas": [{"id": "hu-1"}],
        "plan_id": "plan-1",
    }
    base.update(kwargs)
    return base


class TestSeñalizarHuAprobadas:
    @pytest.mark.asyncio
    async def test_happy_path_returns_completado(self):
        with (
            patch("grafo_3.nodos.señalizar_hu_aprobadas.ws_manager") as mock_ws,
            patch("grafo_3.nodos.señalizar_hu_aprobadas._señalizar", new_callable=AsyncMock),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_ws.close_feature_connections = AsyncMock()
            from grafo_3.nodos.señalizar_hu_aprobadas import señalizar_hu_aprobadas
            result = await señalizar_hu_aprobadas(_estado())

        assert result["fase_actual"] == "COMPLETADO"
        assert result["hu_aprobadas_pendiente"] is True

    @pytest.mark.asyncio
    async def test_does_not_raise_when_señalizar_fails(self):
        with (
            patch("grafo_3.nodos.señalizar_hu_aprobadas.ws_manager") as mock_ws,
            patch("grafo_3.nodos.señalizar_hu_aprobadas._señalizar", new_callable=AsyncMock, side_effect=RuntimeError("http err")),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_ws.close_feature_connections = AsyncMock()
            from grafo_3.nodos.señalizar_hu_aprobadas import señalizar_hu_aprobadas
            result = await señalizar_hu_aprobadas(_estado())  # must not raise

        assert result["fase_actual"] == "COMPLETADO"

    @pytest.mark.asyncio
    async def test_closes_ws_connections(self):
        with (
            patch("grafo_3.nodos.señalizar_hu_aprobadas.ws_manager") as mock_ws,
            patch("grafo_3.nodos.señalizar_hu_aprobadas._señalizar", new_callable=AsyncMock),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_ws.close_feature_connections = AsyncMock()
            from grafo_3.nodos.señalizar_hu_aprobadas import señalizar_hu_aprobadas
            await señalizar_hu_aprobadas(_estado())

        mock_ws.close_feature_connections.assert_called_once_with("feat-1", code=1000)

    @pytest.mark.asyncio
    async def test_broadcasts_grafo_completado(self):
        with (
            patch("grafo_3.nodos.señalizar_hu_aprobadas.ws_manager") as mock_ws,
            patch("grafo_3.nodos.señalizar_hu_aprobadas._señalizar", new_callable=AsyncMock),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_ws.close_feature_connections = AsyncMock()
            from grafo_3.nodos.señalizar_hu_aprobadas import señalizar_hu_aprobadas
            await señalizar_hu_aprobadas(_estado())

        assert mock_ws.broadcast.called
