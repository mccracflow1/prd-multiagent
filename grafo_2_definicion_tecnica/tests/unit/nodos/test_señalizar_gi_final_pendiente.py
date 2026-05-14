"""Tests for grafo_2.nodos.señalizar_gi_final_pendiente (unicode filename)."""
from __future__ import annotations

import importlib
from unittest.mock import AsyncMock, patch

import pytest

# Import via importlib due to unicode filename
_mod = importlib.import_module("grafo_2.nodos.señalizar_gi_final_pendiente")


def _estado(feature_id="feat-1", gi_final_artefacto_id="art-1", sesion_id="ses-1"):
    return {
        "feature_id": feature_id,
        "gi_final_artefacto_id": gi_final_artefacto_id,
        "sesion_id": sesion_id,
        "ronda_actual": 2,
        "items_cerrados": ["item A"],
        "workers_activos": ["SUB_ARQUITECTO"],
    }


class TestSenalizarGiFinalPendiente:
    async def test_returns_completado(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "_señalizar", AsyncMock()), \
             patch.object(_mod, "registrar_cierre_sesion", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.señalizar_gi_final_pendiente(_estado())
        assert result["gi_final_pendiente"] is True
        assert result["fase_actual"] == "COMPLETADO"

    async def test_broadcasts_grafo_completado(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "_señalizar", AsyncMock()), \
             patch.object(_mod, "registrar_cierre_sesion", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            await _mod.señalizar_gi_final_pendiente(_estado())
        calls = [str(c) for c in mock_ws.broadcast.call_args_list]
        assert any("GRAFO_COMPLETADO" in c for c in calls)

    async def test_closes_ws_connections(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "_señalizar", AsyncMock()), \
             patch.object(_mod, "registrar_cierre_sesion", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            await _mod.señalizar_gi_final_pendiente(_estado())
        mock_ws.close_feature_connections.assert_awaited_once_with("feat-1", code=1000)

    async def test_does_not_raise_when_señalizar_fails(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "_señalizar", AsyncMock(side_effect=RuntimeError("http error"))), \
             patch.object(_mod, "registrar_cierre_sesion", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.señalizar_gi_final_pendiente(_estado())
        assert result["fase_actual"] == "COMPLETADO"

    async def test_skips_registrar_cierre_when_no_sesion_id(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "_señalizar", AsyncMock()), \
             patch.object(_mod, "registrar_cierre_sesion", AsyncMock()) as mock_reg, \
             patch.object(_mod, "ws_manager", mock_ws):
            await _mod.señalizar_gi_final_pendiente(_estado(sesion_id=""))
        mock_reg.assert_not_awaited()
