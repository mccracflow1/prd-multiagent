"""Unit tests for grafo_1.nodos.señalizar_completado."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

import grafo_1.nodos.señalizar_completado as _mod_señ


def _make_estado(**overrides):
    base = {
        "feature_id": "feat-comp",
        "gi_artefacto_id": "gi-art-final",
        "ronda_actual": 3,
        "sesion_id": "ses-final",
        "items_cerrados": ["item-A", "item-B"],
        "workers_activos": ["SUB_FUNCIONAL", "SUB_UX"],
    }
    base.update(overrides)
    return base


class TestSeñalizarCompletadoHappy:
    @pytest.mark.asyncio
    async def test_returns_fase_completado(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.señalizar_completado.registrar_cierre_sesion", new_callable=AsyncMock) as mock_reg,
            patch("grafo_1.nodos.señalizar_completado.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await _mod_señ.señalizar_completado(estado)

        assert result["fase_actual"] == "COMPLETADO"

    @pytest.mark.asyncio
    async def test_registers_cierre_sesion_when_sesion_id_present(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.señalizar_completado.registrar_cierre_sesion", new_callable=AsyncMock) as mock_reg,
            patch("grafo_1.nodos.señalizar_completado.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            await _mod_señ.señalizar_completado(estado)

        mock_reg.assert_awaited_once()
        call_kwargs = mock_reg.call_args[1]
        assert call_kwargs["sesion_id"] == "ses-final"
        assert call_kwargs["resumen_cierre"]["rondas_completadas"] == 3

    @pytest.mark.asyncio
    async def test_skips_cierre_sesion_when_no_sesion_id(self):
        estado = _make_estado(sesion_id="")

        with (
            patch("grafo_1.nodos.señalizar_completado.registrar_cierre_sesion", new_callable=AsyncMock) as mock_reg,
            patch("grafo_1.nodos.señalizar_completado.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await _mod_señ.señalizar_completado(estado)

        mock_reg.assert_not_awaited()
        assert result["fase_actual"] == "COMPLETADO"

    @pytest.mark.asyncio
    async def test_broadcasts_grafo_completado_event(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.señalizar_completado.registrar_cierre_sesion", new_callable=AsyncMock),
            patch("grafo_1.nodos.señalizar_completado.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            await _mod_señ.señalizar_completado(estado)

        mock_ws.broadcast.assert_awaited_once()
        args = mock_ws.broadcast.call_args[0]
        assert args[0] == "feat-comp"
        # The evento dict/str should mention GRAFO_COMPLETADO or gi_artefacto_id
        evento = args[1]
        assert "gi-art-final" in str(evento)
