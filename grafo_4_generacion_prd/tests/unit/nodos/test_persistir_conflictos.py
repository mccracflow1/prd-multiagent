"""Unit tests for grafo_4.nodos.persistir_conflictos."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest


class TestPersistirConflictos:
    @pytest.mark.asyncio
    async def test_calls_prd_actualizar(self):
        from grafo_4.nodos.persistir_conflictos import persistir_conflictos
        estado = {
            "prd_id": "prd-1",
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with patch("grafo_4.nodos.persistir_conflictos.prd_actualizar", new_callable=AsyncMock, return_value={}) as mock_upd:
            result = await persistir_conflictos(estado)
        mock_upd.assert_awaited_once()
        assert result == {}

    @pytest.mark.asyncio
    async def test_continues_on_failure(self):
        from grafo_4.nodos.persistir_conflictos import persistir_conflictos
        estado = {
            "prd_id": "prd-1",
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with patch("grafo_4.nodos.persistir_conflictos.prd_actualizar", new_callable=AsyncMock, side_effect=RuntimeError("fail")):
            result = await persistir_conflictos(estado)
        assert result == {}
