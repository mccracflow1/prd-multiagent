"""Unit tests for grafo_3.nodos.leer_adrs."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {"feature_id": "feat-1", "proyecto_id": "proj-1"}
    base.update(kwargs)
    return base


class TestLeerAdrs:
    @pytest.mark.asyncio
    async def test_returns_adrs_list(self):
        adrs = [{"id": "adr-1", "titulo": "Usar PostgreSQL"}]
        with (
            patch("grafo_3.nodos.leer_adrs.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_adrs.mcp_leer_adrs", new_callable=AsyncMock, return_value=adrs),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_adrs import leer_adrs
            result = await leer_adrs(_estado())

        assert result["adrs_contexto"] == adrs

    @pytest.mark.asyncio
    async def test_returns_empty_when_no_adrs(self):
        with (
            patch("grafo_3.nodos.leer_adrs.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_adrs.mcp_leer_adrs", new_callable=AsyncMock, return_value=[]),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_adrs import leer_adrs
            result = await leer_adrs(_estado())

        assert result["adrs_contexto"] == []

    @pytest.mark.asyncio
    async def test_broadcasts_analizando_event(self):
        with (
            patch("grafo_3.nodos.leer_adrs.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_adrs.mcp_leer_adrs", new_callable=AsyncMock, return_value=[]),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_adrs import leer_adrs
            await leer_adrs(_estado())

        mock_ws.broadcast.assert_called_once()

    @pytest.mark.asyncio
    async def test_uses_proyecto_id_from_estado(self):
        captured = {}
        async def fake_leer_adrs(**kwargs):
            captured.update(kwargs)
            return []

        with (
            patch("grafo_3.nodos.leer_adrs.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_adrs.mcp_leer_adrs", side_effect=fake_leer_adrs),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_adrs import leer_adrs
            await leer_adrs(_estado(proyecto_id="proj-99"))

        assert captured.get("proyecto_id") == "proj-99"
