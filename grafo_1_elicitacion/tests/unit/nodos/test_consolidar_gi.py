"""Unit tests for grafo_1.nodos.consolidar_gi."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.nodos.consolidar_gi import _contexto_en_estado_util, _parse_gi, consolidar_gi


# ---------------------------------------------------------------------------
# _contexto_en_estado_util
# ---------------------------------------------------------------------------

class TestContextoEnEstadoUtil:
    def test_empty_dict_is_not_useful(self):
        assert _contexto_en_estado_util({}) is False

    def test_none_like_empty_is_not_useful(self):
        assert _contexto_en_estado_util({"reglasNegocio": []}) is False

    def test_non_empty_list_in_clave_is_useful(self):
        assert _contexto_en_estado_util({"reglasNegocio": [{"id": "r1"}]}) is True

    def test_other_keys_not_canonical_is_not_useful(self):
        assert _contexto_en_estado_util({"otherKey": [{"id": "x"}]}) is False


# ---------------------------------------------------------------------------
# _parse_gi
# ---------------------------------------------------------------------------

class TestParseGi:
    def _log(self):
        m = MagicMock()
        m.warning = MagicMock()
        m.error = MagicMock()
        return m

    def test_valid_json_passes_pydantic(self):
        data = {"featureId": "feat-1", "version": "BORRADOR"}
        result = _parse_gi(json.dumps(data), "feat-1", self._log())
        assert result["featureId"] == "feat-1"

    def test_adds_feature_id_if_missing(self):
        data = {"version": "BORRADOR"}
        result = _parse_gi(json.dumps(data), "feat-X", self._log())
        assert result["featureId"] == "feat-X"

    def test_strips_markdown_fence(self):
        data = {"featureId": "feat-1", "version": "BORRADOR"}
        raw = f"```json\n{json.dumps(data)}\n```"
        result = _parse_gi(raw, "feat-1", self._log())
        assert result["featureId"] == "feat-1"

    def test_invalid_json_returns_error_gi(self):
        result = _parse_gi("NOT JSON", "feat-1", self._log())
        assert result["featureId"] == "feat-1"
        assert "Error" in result.get("descripcionFuncional", "") or len(result.get("itemsAbiertos", [])) > 0


# ---------------------------------------------------------------------------
# consolidar_gi — happy path
# ---------------------------------------------------------------------------

def _make_estado(**overrides):
    base = {
        "feature_id": "feat-gi",
        "ronda_actual": 2,
        "contexto_acumulado": {"reglasNegocio": [{"id": "r1"}]},
        "se_diag": {"diag": True},
        "se_comp": {"comp": True},
        "ajustes_po": None,
    }
    base.update(overrides)
    return base


GI_RAW = json.dumps({
    "featureId": "feat-gi",
    "version": "BORRADOR",
    "descripcionFuncional": "Sistema de login",
    "reglasNegocio": [],
    "casosDeUso": [],
    "criteriosAceptacion": [],
    "stakeholders": [],
    "flujosUX": [],
    "entidadesDatos": [],
    "impacto": {},
    "restriccionesTecnicas": [],
    "requisitosLegales": [],
    "dependenciasExternas": [],
    "casosBorde": [],
    "itemsAbiertos": [],
})


class TestConsolidarGiHappy:
    @pytest.mark.asyncio
    async def test_returns_gi_borrador_and_interrupt_id(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.consolidar_gi._build_llm") as mock_builder,
            patch("grafo_1.nodos.consolidar_gi.upsert_gi_borrador", new_callable=AsyncMock, return_value={"id": "gi-art-1"}) as mock_upsert,
            patch("grafo_1.nodos.consolidar_gi.crear_interrupt", new_callable=AsyncMock, return_value="int-gi-1") as mock_interrupt,
            patch("grafo_1.nodos.consolidar_gi.señalizar_gi_borrador", new_callable=AsyncMock) as mock_señalizar,
            patch("grafo_1.nodos.consolidar_gi.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=MagicMock(content=GI_RAW))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await consolidar_gi(estado)

        assert result["gi_artefacto_id"] == "gi-art-1"
        assert result["interrupt_id_tanda"] == "int-gi-1"
        assert result["fase_actual"] == "REVISION_GI"
        assert result["ajustes_po"] is None
        mock_upsert.assert_awaited_once()
        mock_señalizar.assert_awaited_once_with("feat-gi", "gi-art-1")

    @pytest.mark.asyncio
    async def test_falls_back_to_mcp_when_context_empty(self):
        estado = _make_estado(contexto_acumulado={})

        with (
            patch("grafo_1.nodos.consolidar_gi._build_llm") as mock_builder,
            patch("grafo_1.nodos.consolidar_gi.leer_contexto_sesion", new_callable=AsyncMock, return_value={"reglasNegocio": [{"id": "r2"}]}) as mock_leer,
            patch("grafo_1.nodos.consolidar_gi.upsert_gi_borrador", new_callable=AsyncMock, return_value={"id": "gi-art-2"}),
            patch("grafo_1.nodos.consolidar_gi.crear_interrupt", new_callable=AsyncMock, return_value="int-gi-2"),
            patch("grafo_1.nodos.consolidar_gi.señalizar_gi_borrador", new_callable=AsyncMock),
            patch("grafo_1.nodos.consolidar_gi.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=MagicMock(content=GI_RAW))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            await consolidar_gi(estado)

        mock_leer.assert_awaited_once_with("feat-gi")

    @pytest.mark.asyncio
    async def test_includes_ajustes_in_prompt_when_present(self):
        estado = _make_estado(ajustes_po="Necesita más detalle en flujos UX")

        with (
            patch("grafo_1.nodos.consolidar_gi._build_llm") as mock_builder,
            patch("grafo_1.nodos.consolidar_gi.upsert_gi_borrador", new_callable=AsyncMock, return_value={"id": "gi-art-3"}),
            patch("grafo_1.nodos.consolidar_gi.crear_interrupt", new_callable=AsyncMock, return_value="int-gi-3"),
            patch("grafo_1.nodos.consolidar_gi.señalizar_gi_borrador", new_callable=AsyncMock),
            patch("grafo_1.nodos.consolidar_gi.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=MagicMock(content=GI_RAW))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            await consolidar_gi(estado)

        # Verify ainvoke was called (with user_content that includes ajustes)
        llm.ainvoke.assert_awaited_once()
        call_messages = llm.ainvoke.call_args[0][0]
        assert any("Necesita más detalle" in (m.content or "") for m in call_messages)


class TestConsolidarGiError:
    @pytest.mark.asyncio
    async def test_llm_exception_returns_error_state_and_broadcasts(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.consolidar_gi._build_llm") as mock_builder,
            patch("grafo_1.nodos.consolidar_gi.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM crashed"))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await consolidar_gi(estado)

        assert result["fase_actual"] == "ERROR"
        assert "LLM crashed" in result["error_mensaje"]
        # broadcast is called twice: ANALIZANDO + GRAFO_ERROR
        assert mock_ws.broadcast.await_count >= 1
