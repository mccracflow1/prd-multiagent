"""Unit tests for grafo_1.nodos.persistir_contexto."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.nodos.persistir_contexto import _parse_contexto, persistir_contexto


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_estado(**overrides):
    base = {
        "feature_id": "feat-123",
        "ronda_actual": 1,
        "contexto_acumulado": {"existing": "data"},
        "aportes_ronda": [{"worker": "SUB_FUNCIONAL", "aportes": {}}],
        "respuesta_po": None,
        "se_diag": {"diag": True},
        "se_comp": {"comp": True},
        "items_abiertos": ["item-1"],
    }
    base.update(overrides)
    return base


def _make_llm_response(content: str):
    mock_resp = MagicMock()
    mock_resp.content = content
    return mock_resp


# ---------------------------------------------------------------------------
# _parse_contexto
# ---------------------------------------------------------------------------

class TestParseContexto:
    def _log(self):
        log = MagicMock()
        log.warning = MagicMock()
        return log

    def test_valid_json(self):
        raw = '{"reglasNegocio": []}'
        result = _parse_contexto(raw, {}, [], self._log())
        assert result == {"reglasNegocio": []}

    def test_strips_markdown_fence(self):
        raw = "```json\n{\"reglasNegocio\": []}\n```"
        result = _parse_contexto(raw, {}, [], self._log())
        assert result == {"reglasNegocio": []}

    def test_invalid_json_returns_fallback_with_aportes(self):
        fallback = {"old": "data"}
        aportes = [{"w": "1"}]
        result = _parse_contexto("NOT JSON", fallback, aportes, self._log())
        assert result["old"] == "data"
        assert result["aportes_sin_sintetizar"] == aportes


# ---------------------------------------------------------------------------
# persistir_contexto — happy path (no respuesta_po)
# ---------------------------------------------------------------------------

class TestPersistirContextoHappy:
    @pytest.mark.asyncio
    async def test_happy_path_returns_nuevo_contexto(self):
        nuevo = {"reglasNegocio": [{"id": "r1"}]}
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.persistir_contexto._build_llm") as mock_llm_builder,
            patch("grafo_1.nodos.persistir_contexto.upsert_contexto_sesion", new_callable=AsyncMock) as mock_upsert,
            patch("grafo_1.nodos.persistir_contexto.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(json.dumps(nuevo)))
            mock_llm_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await persistir_contexto(estado)

        assert result["contexto_acumulado"] == nuevo
        assert result["aportes_ronda"] == []
        assert result["respuesta_po"] is None
        mock_upsert.assert_awaited_once_with("feat-123", nuevo)

    @pytest.mark.asyncio
    async def test_broadcasts_ronda_completada(self):
        nuevo = {"reglasNegocio": []}
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.persistir_contexto._build_llm") as mock_llm_builder,
            patch("grafo_1.nodos.persistir_contexto.upsert_contexto_sesion", new_callable=AsyncMock),
            patch("grafo_1.nodos.persistir_contexto.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(json.dumps(nuevo)))
            mock_llm_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            await persistir_contexto(estado)

        mock_ws.broadcast.assert_awaited_once()
        call_args = mock_ws.broadcast.call_args[0]
        assert call_args[0] == "feat-123"


# ---------------------------------------------------------------------------
# persistir_contexto — with respuesta_po
# ---------------------------------------------------------------------------

class TestPersistirContextoConRespuestaPO:
    @pytest.mark.asyncio
    async def test_registers_po_response_when_tanda_and_text_present(self):
        nuevo = {"alcanceMVP": "MVP"}
        estado = _make_estado(
            tanda_id="tanda-99",
            respuesta_po={
                "payload": {
                    "tanda_id": "tanda-99",
                    "respuesta": "respuesta del PO",
                    "preguntas_tanda": [{"id": "q1", "texto": "¿Qué?"}],
                }
            },
        )

        with (
            patch("grafo_1.nodos.persistir_contexto._build_llm") as mock_llm_builder,
            patch("grafo_1.nodos.persistir_contexto.upsert_contexto_sesion", new_callable=AsyncMock),
            patch("grafo_1.nodos.persistir_contexto.registrar_respuesta_po", new_callable=AsyncMock) as mock_reg,
            patch("grafo_1.nodos.persistir_contexto.ws_manager") as mock_ws,
            patch("grafo_1.nodos.persistir_contexto.get_settings") as mock_cfg,
        ):
            mock_cfg.return_value.po_actor_id = "po-actor"
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(json.dumps(nuevo)))
            mock_llm_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await persistir_contexto(estado)

        mock_reg.assert_awaited_once()
        assert result["respuesta_po"] is None


# ---------------------------------------------------------------------------
# persistir_contexto — error fallback
# ---------------------------------------------------------------------------

class TestPersistirContextoError:
    @pytest.mark.asyncio
    async def test_llm_exception_returns_fallback(self):
        estado = _make_estado(ronda_actual=2)

        with (
            patch("grafo_1.nodos.persistir_contexto._build_llm") as mock_llm_builder,
            patch("grafo_1.nodos.persistir_contexto.upsert_contexto_sesion", new_callable=AsyncMock),
            patch("grafo_1.nodos.persistir_contexto.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM down"))
            mock_llm_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await persistir_contexto(estado)

        assert result["aportes_ronda"] == []
        assert result["respuesta_po"] is None
        # Fallback merges ronda key
        assert "ronda_2_aportes" in result["contexto_acumulado"]
