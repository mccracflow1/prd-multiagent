"""Tests for grafo_2.nodos.consolidar_gi_final."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.consolidar_gi_final as _mod


def _estado(feature_id="feat-1", ajustes_lt=None, gi_final=None):
    return {
        "feature_id": feature_id,
        "ronda_actual": 2,
        "gi_borrador": {"descripcionFuncional": "feature", "stack": ["Python"]},
        "contexto_acumulado": {
            "componentesTecnicos": [{"nombre": "API"}],
        },
        "adrs_escritos": [],
        "ajustes_lt": ajustes_lt,
        "secciones_ajustadas": [],
        "gi_final": gi_final,
    }


def _mock_llm(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=resp)
    return llm


class TestConsolidarGiFinal:
    async def test_returns_gi_final_on_success(self) -> None:
        gi = {"featureId": "feat-1", "componentesTecnicos": [], "adrs": []}
        llm = _mock_llm(json.dumps(gi))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "upsert_gi_final", AsyncMock(return_value={"id": "art-1"})), \
             patch.object(_mod, "crear_interrupt", AsyncMock(return_value="int-1")), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.consolidar_gi_final(_estado())
        assert result["gi_final"]["featureId"] == "feat-1"
        assert result["interrupt_id_revision"] == "int-1"
        assert result["fase_actual"] == "REVISION_GI"

    async def test_returns_error_state_on_exception(self) -> None:
        llm = MagicMock()
        llm.ainvoke = AsyncMock(side_effect=RuntimeError("llm down"))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.consolidar_gi_final(_estado())
        assert result["fase_actual"] == "ERROR"

    async def test_reads_context_from_mcp_when_estado_empty(self) -> None:
        estado = {
            "feature_id": "feat-1",
            "ronda_actual": 1,
            "gi_borrador": {},
            "contexto_acumulado": {},  # empty — should trigger MCP read
            "adrs_escritos": [],
            "ajustes_lt": None,
            "secciones_ajustadas": [],
            "gi_final": None,
        }
        gi = {"featureId": "feat-1"}
        llm = _mock_llm(json.dumps(gi))
        mock_ws = AsyncMock()
        mcp_ctx = {"componentesTecnicos": [{"nombre": "X"}]}
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "leer_contexto_tecnico", AsyncMock(return_value=mcp_ctx)) as mock_leer, \
             patch.object(_mod, "upsert_gi_final", AsyncMock(return_value={"id": "art-1"})), \
             patch.object(_mod, "crear_interrupt", AsyncMock(return_value="int-1")), \
             patch.object(_mod, "ws_manager", mock_ws):
            await _mod.consolidar_gi_final(estado)
        # leer_contexto_tecnico should have been called
        mock_leer.assert_awaited_once_with("feat-1")

    async def test_applies_merge_quirurgico_when_ajustes(self) -> None:
        gi_previo = {"featureId": "feat-1", "componentesTecnicos": [{"nombre": "Old"}], "adrs": []}
        gi_nuevo = {"featureId": "feat-1", "componentesTecnicos": [{"nombre": "New"}], "adrs": []}
        llm = _mock_llm(json.dumps(gi_nuevo))
        mock_ws = AsyncMock()
        estado = _estado(ajustes_lt="cambiar componentes", gi_final=gi_previo)
        estado["secciones_ajustadas"] = ["componentesTecnicos"]
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "upsert_gi_final", AsyncMock(return_value={"id": "art-1"})), \
             patch.object(_mod, "crear_interrupt", AsyncMock(return_value="int-1")), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.consolidar_gi_final(estado)
        # After merge quirúrgico, componentesTecnicos should be from gi_nuevo
        assert result["gi_final"]["componentesTecnicos"] == [{"nombre": "New"}]


class TestExtraerStack:
    def test_extracts_from_stack_key(self) -> None:
        gi = {"stack": ["Python", "FastAPI"]}
        assert _mod._extraer_stack(gi) == ["Python", "FastAPI"]

    def test_deduplicates(self) -> None:
        gi = {"stack": ["Python"], "tecnologias": ["Python", "FastAPI"]}
        result = _mod._extraer_stack(gi)
        assert result.count("Python") == 1

    def test_empty_gi(self) -> None:
        assert _mod._extraer_stack({}) == []


class TestParseGiFinal:
    def test_parses_valid_json(self) -> None:
        raw = '{"featureId": "x"}'
        log = MagicMock()
        result = _mod._parse_gi_final(raw, "x", log)
        assert result["featureId"] == "x"

    def test_returns_fallback_on_invalid_json(self) -> None:
        log = MagicMock()
        result = _mod._parse_gi_final("not json", "x", log)
        assert result["tipo_artefacto"] == "GI_FINAL"
