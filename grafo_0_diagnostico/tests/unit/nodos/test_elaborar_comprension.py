"""Tests unitarios para grafo_0.nodos.elaborar_comprension."""
from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.elaborar_comprension import elaborar_comprension

_FEATURE_ID = "550e8400-e29b-41d4-a716-446655440000"


def _estado(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "feature_id": _FEATURE_ID,
        "titulo_idea": "Portal de facturas",
        "descripcion_idea": "Ver facturas",
        "titulo_idea_actualizado": None,
        "descripcion_idea_actualizada": None,
        "se_diag": {"tipo_artefacto": "SE_DIAG", "version": 1},
        "reintentos_llm": 0,
    }
    base.update(overrides)
    return base


def _mock_se_comp() -> MagicMock:
    m = MagicMock()
    m.model_copy.return_value = m
    m.model_dump.return_value = {
        "tipo_artefacto": "SE_COMP",
        "feature_id": _FEATURE_ID,
        "queSeVaAConstruir": "Módulo de facturas",
        "objetivoNegocio": "Reducir llamadas",
        "valorEntregado": "Descarga sin asistencia",
        "alcance": "PDF/CSV",
        "fueraDeAlcance": "Pago",
        "version": 1,
    }
    return m


def _make_tracer() -> MagicMock:
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


@pytest.mark.asyncio
async def test_elaborar_comprension_retorna_se_comp() -> None:
    mock_comp = _mock_se_comp()
    mock_structured = AsyncMock(return_value=mock_comp)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.elaborar_comprension.ws_manager") as mock_ws,
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        result = await elaborar_comprension(_estado())

    assert "se_comp" in result
    assert result["fase_actual"] == "FASE_1"
    assert result["reintentos_llm"] == 0
    mock_ws.broadcast.assert_called_once()


@pytest.mark.asyncio
async def test_elaborar_comprension_fuerza_feature_id() -> None:
    mock_comp = _mock_se_comp()
    mock_structured = AsyncMock(return_value=mock_comp)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.elaborar_comprension.ws_manager") as mock_ws,
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        await elaborar_comprension(_estado())

    mock_comp.model_copy.assert_called_once_with(update={"feature_id": _FEATURE_ID})


@pytest.mark.asyncio
async def test_elaborar_comprension_usa_titulo_actualizado() -> None:
    mock_comp = _mock_se_comp()
    mock_structured = AsyncMock(return_value=mock_comp)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.elaborar_comprension.ws_manager") as mock_ws,
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        result = await elaborar_comprension(
            _estado(titulo_idea_actualizado="Título corregido", descripcion_idea_actualizada="Desc corregida")
        )

    assert "se_comp" in result


@pytest.mark.asyncio
async def test_elaborar_comprension_llm_falla_propaga() -> None:
    mock_structured = AsyncMock(side_effect=RuntimeError("timeout"))
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.elaborar_comprension.ws_manager") as mock_ws,
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        with pytest.raises(RuntimeError, match="timeout"):
            await elaborar_comprension(_estado())
