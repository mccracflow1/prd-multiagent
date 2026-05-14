"""Tests for grafo_2.nodos.leer_contexto_inicial."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import grafo_2.nodos.leer_contexto_inicial as _mod


def _estado(feature_id="feat-1", repo_url=None):
    return {"feature_id": feature_id, "repo_url": repo_url}


class TestLeerContextoInicial:
    async def test_returns_error_when_no_gi_borrador(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_gi_borrador", AsyncMock(return_value=None)), \
             patch.object(_mod, "leer_se_diag", AsyncMock(return_value={})), \
             patch.object(_mod, "leer_se_comp", AsyncMock(return_value={})), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_contexto_inicial(_estado())
        assert result["fase_actual"] == "ERROR"
        assert "GI Borrador" in result["error_mensaje"]

    async def test_extracts_contenido_from_wrapper(self) -> None:
        gi_wrapper = {"id": "art-1", "contenido": {"descripcionFuncional": "foo"}}
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_gi_borrador", AsyncMock(return_value=gi_wrapper)), \
             patch.object(_mod, "leer_se_diag", AsyncMock(return_value={})), \
             patch.object(_mod, "leer_se_comp", AsyncMock(return_value={})), \
             patch.object(_mod, "crear_sesion_tecnica", AsyncMock(return_value="ses-1")), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_contexto_inicial(_estado())
        assert result["gi_borrador"] == {"descripcionFuncional": "foo"}
        assert result["sesion_id"] == "ses-1"

    async def test_uses_gi_directly_when_no_contenido_key(self) -> None:
        gi_direct = {"descripcionFuncional": "direct"}
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_gi_borrador", AsyncMock(return_value=gi_direct)), \
             patch.object(_mod, "leer_se_diag", AsyncMock(return_value={})), \
             patch.object(_mod, "leer_se_comp", AsyncMock(return_value={})), \
             patch.object(_mod, "crear_sesion_tecnica", AsyncMock(return_value=None)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_contexto_inicial(_estado())
        assert result["gi_borrador"] == gi_direct

    async def test_clones_repo_when_repo_url_present(self) -> None:
        gi_wrapper = {"id": "art-1", "contenido": {}}
        repo_ctx = {"tree": ["src/"], "manifests": {}}
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_gi_borrador", AsyncMock(return_value=gi_wrapper)), \
             patch.object(_mod, "leer_se_diag", AsyncMock(return_value={})), \
             patch.object(_mod, "leer_se_comp", AsyncMock(return_value={})), \
             patch.object(_mod, "crear_sesion_tecnica", AsyncMock(return_value=None)), \
             patch.object(_mod, "analizar_repositorio", AsyncMock(return_value=repo_ctx)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_contexto_inicial(_estado(repo_url="https://github.com/x/y"))
        assert result["repo_context"] == repo_ctx

    async def test_repo_clone_error_is_silent(self) -> None:
        gi_wrapper = {"id": "art-1", "contenido": {}}
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_gi_borrador", AsyncMock(return_value=gi_wrapper)), \
             patch.object(_mod, "leer_se_diag", AsyncMock(return_value={})), \
             patch.object(_mod, "leer_se_comp", AsyncMock(return_value={})), \
             patch.object(_mod, "crear_sesion_tecnica", AsyncMock(return_value=None)), \
             patch.object(_mod, "analizar_repositorio", AsyncMock(side_effect=RuntimeError("clone fail"))), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_contexto_inicial(_estado(repo_url="https://github.com/x/y"))
        assert result["repo_context"] is None
        assert result["fase_actual"] == "INICIANDO"
