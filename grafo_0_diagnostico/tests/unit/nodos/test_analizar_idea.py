"""Tests unitarios para grafo_0.nodos.analizar_idea."""
from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.analizar_idea import analizar_idea, _proyectar_features, _proyectar_componentes

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FEATURE_ID = "550e8400-e29b-41d4-a716-446655440000"


def _estado(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "feature_id": _FEATURE_ID,
        "titulo_idea": "Portal de facturas",
        "descripcion_idea": "Ver y descargar facturas",
        "adrs_contexto": [],
        "features_existentes": [],
        "se_diag_previo": None,
        "se_comp_previo": None,
        "gi_previo": None,
        "componentes_proyecto": [],
        "correcciones_diag": None,
        "reintentos_llm": 0,
    }
    base.update(overrides)
    return base


def _mock_se_diag(feature_id: str = _FEATURE_ID) -> MagicMock:
    m = MagicMock()
    m.model_copy.return_value = m
    m.model_dump.return_value = {
        "tipo_artefacto": "SE_DIAG",
        "feature_id": feature_id,
        "vaciosDetectados": [],
        "supuestosImplicitos": [],
        "contradiccionesDetectadas": [],
        "evaluacionAlcance": {"tipo": "FEATURE", "justificacion": "ok"},
        "conflictosADR": [],
        "version": 1,
    }
    return m


# ---------------------------------------------------------------------------
# _proyectar_features / _proyectar_componentes
# ---------------------------------------------------------------------------


def test_proyectar_features_filtra_campos() -> None:
    features = [{"titulo_idea": "A", "descripcion_idea": "B", "estado_flujo_feature": "C", "extra": "X"}]
    result = _proyectar_features(features)
    assert result == [{"titulo_idea": "A", "descripcion_idea": "B", "estado_flujo_feature": "C"}]


def test_proyectar_componentes_filtra_campos() -> None:
    comps = [{"nombre": "N", "responsabilidad": "R", "feature_titulo": "F", "extra": "Y"}]
    result = _proyectar_componentes(comps)
    assert result == [{"nombre": "N", "responsabilidad": "R", "feature_titulo": "F"}]


# ---------------------------------------------------------------------------
# analizar_idea — happy path
# ---------------------------------------------------------------------------


def _llm_patches(mock_llm: MagicMock, mock_tracer: MagicMock):
    """Returns a context manager with all LLM-related patches for analizar_idea."""
    from contextlib import ExitStack
    stack = ExitStack()
    stack.enter_context(patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm))
    stack.enter_context(patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer))
    stack.enter_context(patch("grafo_0.observabilidad.metricas.grafo_tokens_total"))
    return stack


def _make_tracer() -> MagicMock:
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


@pytest.mark.asyncio
async def test_analizar_idea_retorna_se_diag() -> None:
    mock_llm_result = _mock_se_diag()
    mock_structured = AsyncMock(return_value=mock_llm_result)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.analizar_idea.ws_manager") as mock_ws,
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        result = await analizar_idea(_estado())

    assert "se_diag" in result
    assert result["fase_actual"] == "FASE_0"
    assert result["reintentos_llm"] == 0
    mock_ws.broadcast.assert_called_once()


@pytest.mark.asyncio
async def test_analizar_idea_fuerza_feature_id() -> None:
    """model_copy debe llamarse con feature_id correcto."""
    mock_llm_result = _mock_se_diag()
    mock_structured = AsyncMock(return_value=mock_llm_result)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.analizar_idea.ws_manager") as mock_ws,
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        await analizar_idea(_estado())

    mock_llm_result.model_copy.assert_called_once_with(update={"feature_id": _FEATURE_ID})


@pytest.mark.asyncio
async def test_analizar_idea_con_adrs_y_features() -> None:
    """Pasa cuando se proveen ADRs y features existentes."""
    mock_llm_result = _mock_se_diag()
    mock_structured = AsyncMock(return_value=mock_llm_result)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    estado = _estado(
        adrs_contexto=[{"titulo": "ADR-001", "decision": "usar REST"}],
        features_existentes=[{"titulo_idea": "F1", "descripcion_idea": "d1", "estado_flujo_feature": "ACTIVO"}],
        componentes_proyecto=[{"nombre": "API", "responsabilidad": "gateway", "feature_titulo": "F0"}],
        se_diag_previo={"tipo_artefacto": "SE_DIAG"},
        se_comp_previo={"tipo_artefacto": "SE_COMP"},
        gi_previo={"tipo_artefacto": "GI", "contenido": {}},
        correcciones_diag="Ampliar descripción",
    )

    with (
        patch("grafo_0.nodos.analizar_idea.ws_manager") as mock_ws,
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        result = await analizar_idea(estado)

    assert "se_diag" in result


@pytest.mark.asyncio
async def test_analizar_idea_llm_falla_propaga_excepcion() -> None:
    """Si LLM lanza, la excepción se propaga (RetryPolicy del grafo la maneja)."""
    mock_structured = AsyncMock(side_effect=RuntimeError("LLM timeout"))
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.analizar_idea.ws_manager") as mock_ws,
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        with pytest.raises(RuntimeError, match="LLM timeout"):
            await analizar_idea(_estado())
