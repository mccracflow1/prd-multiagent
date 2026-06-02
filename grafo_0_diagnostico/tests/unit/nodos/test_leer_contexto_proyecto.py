"""Unit tests for grafo_0.nodos.leer_contexto_proyecto."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from grafo_0.nodos.leer_contexto_proyecto import leer_contexto_proyecto

_FEATURES = [{"titulo_idea": "Feature A", "descripcion_idea": "Desc A"}]
_SE_DIAG = {"feature_id": "feat-1", "resumen": "Diagnóstico previo"}
_SE_COMP = {"feature_id": "feat-1"}
_GI = {"tipo_artefacto": "GI_FINAL", "contenido": {}}
_COMPONENTES = [{"nombre": "AuthService", "responsabilidad": "Autenticación"}]


@pytest.mark.asyncio
async def test_leer_contexto_proyecto_populates_all_fields():
    estado = {"feature_id": "feat-1", "proyecto_id": "proj-1"}

    with (
        patch("grafo_0.nodos.leer_contexto_proyecto.listar_features_proyecto", new=AsyncMock(return_value=_FEATURES)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_diagnostico_previo", new=AsyncMock(return_value=_SE_DIAG)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_comprension_previa", new=AsyncMock(return_value=_SE_COMP)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_gi_disponible", new=AsyncMock(return_value=_GI)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_componentes_proyecto", new=AsyncMock(return_value=_COMPONENTES)),
    ):
        result = await leer_contexto_proyecto(estado)

    assert result["features_existentes"] == _FEATURES
    assert result["se_diag_previo"] == _SE_DIAG
    assert result["se_comp_previo"] == _SE_COMP
    assert result["gi_previo"] == _GI
    assert result["componentes_proyecto"] == _COMPONENTES


@pytest.mark.asyncio
async def test_leer_contexto_proyecto_graceful_degradation():
    """Each tool failure results in empty/None, not an exception."""
    estado = {"feature_id": "feat-1", "proyecto_id": "proj-1"}

    with (
        patch("grafo_0.nodos.leer_contexto_proyecto.listar_features_proyecto", new=AsyncMock(side_effect=RuntimeError("fail"))),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_diagnostico_previo", new=AsyncMock(side_effect=RuntimeError("fail"))),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_comprension_previa", new=AsyncMock(side_effect=RuntimeError("fail"))),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_gi_disponible", new=AsyncMock(side_effect=RuntimeError("fail"))),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_componentes_proyecto", new=AsyncMock(side_effect=RuntimeError("fail"))),
    ):
        result = await leer_contexto_proyecto(estado)

    assert result["features_existentes"] == []
    assert result["se_diag_previo"] is None
    assert result["se_comp_previo"] is None
    assert result["gi_previo"] is None
    assert result["componentes_proyecto"] == []


@pytest.mark.asyncio
async def test_leer_contexto_proyecto_componentes_use_feature_list():
    """componentes are fetched with the features list returned by listar_features."""
    estado = {"feature_id": "feat-1", "proyecto_id": "proj-1"}

    mock_componentes = AsyncMock(return_value=_COMPONENTES)

    with (
        patch("grafo_0.nodos.leer_contexto_proyecto.listar_features_proyecto", new=AsyncMock(return_value=_FEATURES)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_diagnostico_previo", new=AsyncMock(return_value=None)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_comprension_previa", new=AsyncMock(return_value=None)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_gi_disponible", new=AsyncMock(return_value=None)),
        patch("grafo_0.nodos.leer_contexto_proyecto.leer_componentes_proyecto", mock_componentes),
    ):
        await leer_contexto_proyecto(estado)

    mock_componentes.assert_awaited_once_with(_FEATURES)
