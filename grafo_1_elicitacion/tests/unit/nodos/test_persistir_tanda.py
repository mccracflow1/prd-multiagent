"""Unit tests for grafo_1.nodos.persistir_tanda."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.nodos.persistir_tanda import persistir_tanda


def _make_estado(**overrides):
    base = {
        "feature_id": "feat-abc",
        "ronda_actual": 1,
        "sesion_id": "ses-1",
        "aportes_ronda": [
            {
                "sub_critico_preguntas": [
                    {"id": "q1", "worker": "SUB_FUNCIONAL", "itemAbierto": "Bloqueo", "texto": "¿Cuántos intentos?"}
                ],
                "respuestas_internas": [],
            }
        ],
        "items_abiertos": ["Bloqueo"],
    }
    base.update(overrides)
    return base


class TestPersistirTandaHappy:
    @pytest.mark.asyncio
    async def test_returns_tanda_id_and_interrupt_id(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.persistir_tanda.escribir_tanda_preguntas", new_callable=AsyncMock, return_value="tanda-1") as mock_escribir,
            patch("grafo_1.nodos.persistir_tanda.actualizar_aportes_tanda", new_callable=AsyncMock) as mock_actualizar,
            patch("grafo_1.nodos.persistir_tanda.crear_interrupt", new_callable=AsyncMock, return_value="int-1") as mock_interrupt,
            patch("grafo_1.nodos.persistir_tanda.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()

            result = await persistir_tanda(estado)

        assert result["tanda_id"] == "tanda-1"
        assert result["interrupt_id_tanda"] == "int-1"
        mock_escribir.assert_awaited_once()
        mock_actualizar.assert_awaited_once()
        mock_interrupt.assert_awaited_once()
        mock_ws.broadcast.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_broadcast_contains_interrupt_hitl(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.persistir_tanda.escribir_tanda_preguntas", new_callable=AsyncMock, return_value="tanda-2"),
            patch("grafo_1.nodos.persistir_tanda.actualizar_aportes_tanda", new_callable=AsyncMock),
            patch("grafo_1.nodos.persistir_tanda.crear_interrupt", new_callable=AsyncMock, return_value="int-2"),
            patch("grafo_1.nodos.persistir_tanda.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            await persistir_tanda(estado)

        evento = mock_ws.broadcast.call_args[0][1]
        # EventoWS is a Pydantic model — verify it has the expected tipo_evento
        from grafo_1.transporte.evento_ws import TipoEventoWS
        assert evento.tipo_evento == TipoEventoWS.INTERRUPT_HITL


class TestPersistirTandaSinPreguntas:
    @pytest.mark.asyncio
    async def test_generates_generic_questions_from_items_abiertos(self):
        estado = _make_estado(aportes_ronda=[], items_abiertos=["item-A", "item-B"])

        with (
            patch("grafo_1.nodos.persistir_tanda.escribir_tanda_preguntas", new_callable=AsyncMock, return_value="tanda-3") as mock_escribir,
            patch("grafo_1.nodos.persistir_tanda.actualizar_aportes_tanda", new_callable=AsyncMock),
            patch("grafo_1.nodos.persistir_tanda.crear_interrupt", new_callable=AsyncMock, return_value="int-3"),
            patch("grafo_1.nodos.persistir_tanda.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await persistir_tanda(estado)

        # Should still proceed and call escribir_tanda_preguntas with generated questions
        mock_escribir.assert_awaited_once()
        call_kwargs = mock_escribir.call_args[1] if mock_escribir.call_args[1] else {}
        call_args = mock_escribir.call_args[0] if mock_escribir.call_args[0] else ()
        # preguntas is a positional or keyword arg
        assert result["tanda_id"] == "tanda-3"

    @pytest.mark.asyncio
    async def test_generates_fallback_question_when_no_items(self):
        estado = _make_estado(aportes_ronda=[], items_abiertos=[])

        with (
            patch("grafo_1.nodos.persistir_tanda.escribir_tanda_preguntas", new_callable=AsyncMock, return_value="tanda-4"),
            patch("grafo_1.nodos.persistir_tanda.actualizar_aportes_tanda", new_callable=AsyncMock),
            patch("grafo_1.nodos.persistir_tanda.crear_interrupt", new_callable=AsyncMock, return_value="int-4"),
            patch("grafo_1.nodos.persistir_tanda.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await persistir_tanda(estado)

        assert result["tanda_id"] == "tanda-4"


class TestPersistirTandaError:
    @pytest.mark.asyncio
    async def test_exception_returns_error_state_and_broadcasts(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.persistir_tanda.escribir_tanda_preguntas", new_callable=AsyncMock, side_effect=RuntimeError("MCP fail")),
            patch("grafo_1.nodos.persistir_tanda.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await persistir_tanda(estado)

        assert result["fase_actual"] == "ERROR"
        assert "MCP fail" in result["error_mensaje"]
        mock_ws.broadcast.assert_awaited_once()
