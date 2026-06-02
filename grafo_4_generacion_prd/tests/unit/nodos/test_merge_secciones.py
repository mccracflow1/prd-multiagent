"""Unit tests for grafo_4.nodos.merge_secciones."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest


class TestMergeSecciones:
    @pytest.mark.asyncio
    async def test_merges_new_sections(self):
        from grafo_4.nodos.merge_secciones import merge_secciones
        estado = {
            "prd_id": "prd-1",
            "secciones_prd": {"W1": "old"},
            "_secciones_nuevas": {"W1": "new", "W2": "sec2"},
            "_mapa_conflictos_crudo": {"detectados": [], "resueltos": []},
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with patch("grafo_4.nodos.merge_secciones.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            result = await merge_secciones(estado)
        assert result["secciones_prd"]["W1"] == "new"
        assert result["secciones_prd"]["W2"] == "sec2"

    @pytest.mark.asyncio
    async def test_broadcasts_when_new_conflicts(self):
        from grafo_4.nodos.merge_secciones import merge_secciones
        estado = {
            "prd_id": "prd-1",
            "secciones_prd": {},
            "_secciones_nuevas": {},
            "_mapa_conflictos_crudo": {"detectados": [{"id": "c1", "desc": "conflict"}], "resueltos": []},
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with patch("grafo_4.nodos.merge_secciones.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await merge_secciones(estado)
        mock_ws.broadcast.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_clears_temp_fields(self):
        from grafo_4.nodos.merge_secciones import merge_secciones
        estado = {
            "prd_id": "prd-1",
            "secciones_prd": {},
            "_secciones_nuevas": {"W3": "data"},
            "_mapa_conflictos_crudo": {"detectados": [], "resueltos": []},
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with patch("grafo_4.nodos.merge_secciones.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            result = await merge_secciones(estado)
        assert result["_secciones_nuevas"] == {}
        assert result["_mapa_conflictos_crudo"] == {}
