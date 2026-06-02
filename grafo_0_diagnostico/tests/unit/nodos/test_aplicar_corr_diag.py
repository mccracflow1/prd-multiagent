"""Tests unitarios para grafo_0.nodos.aplicar_corr_diag."""
from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.aplicar_corr_diag import aplicar_corr_diag

_FEATURE_ID = "550e8400-e29b-41d4-a716-446655440000"


def _estado(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "feature_id": _FEATURE_ID,
        "titulo_idea": "Portal de facturas",
        "descripcion_idea": "Ver facturas",
        "titulo_idea_actualizado": None,
        "descripcion_idea_actualizada": None,
        "se_diag": {"tipo_artefacto": "SE_DIAG", "version": 1},
        "correcciones_diag": "Ampliar descripción de roles",
        "adrs_contexto": [],
        "features_existentes": [],
        "componentes_proyecto": [],
        "reintentos_llm": 0,
    }
    base.update(overrides)
    return base


def _mock_se_diag_nuevo() -> MagicMock:
    m = MagicMock()
    m.version = 2
    m.model_copy.return_value = m
    m.model_dump.return_value = {"tipo_artefacto": "SE_DIAG", "version": 2}
    return m


def _make_tracer() -> MagicMock:
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


@pytest.mark.asyncio
async def test_aplicar_corr_diag_retorna_se_diag_actualizado() -> None:
    mock_nuevo = _mock_se_diag_nuevo()
    mock_structured = AsyncMock(return_value=mock_nuevo)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.aplicar_corr_diag.ws_manager") as mock_ws,
        patch("grafo_0.nodos.aplicar_corr_diag.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        result = await aplicar_corr_diag(_estado())

    assert "se_diag" in result
    assert result["reintentos_llm"] == 0
    mock_ws.broadcast.assert_called_once()


@pytest.mark.asyncio
async def test_aplicar_corr_diag_incrementa_version() -> None:
    """model_copy debe recibir version=version_actual+1."""
    mock_nuevo = _mock_se_diag_nuevo()
    mock_structured = AsyncMock(return_value=mock_nuevo)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.aplicar_corr_diag.ws_manager") as mock_ws,
        patch("grafo_0.nodos.aplicar_corr_diag.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        await aplicar_corr_diag(_estado())

    call_kwargs = mock_nuevo.model_copy.call_args[1]["update"]
    assert call_kwargs["version"] == 2  # version_actual(1) + 1
    assert call_kwargs["feature_id"] == _FEATURE_ID
    assert call_kwargs["correccionesPO"] == "Ampliar descripción de roles"


@pytest.mark.asyncio
async def test_aplicar_corr_diag_usa_titulo_actualizado() -> None:
    """Si titulo_idea_actualizado está disponible, se usa en el prompt (sin error)."""
    mock_nuevo = _mock_se_diag_nuevo()
    mock_structured = AsyncMock(return_value=mock_nuevo)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.aplicar_corr_diag.ws_manager") as mock_ws,
        patch("grafo_0.nodos.aplicar_corr_diag.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        result = await aplicar_corr_diag(_estado(titulo_idea_actualizado="Nuevo título"))

    assert "se_diag" in result


@pytest.mark.asyncio
async def test_aplicar_corr_diag_llm_falla_propaga() -> None:
    mock_structured = AsyncMock(side_effect=ValueError("LLM error"))
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = MagicMock(ainvoke=mock_structured)

    with (
        patch("grafo_0.nodos.aplicar_corr_diag.ws_manager") as mock_ws,
        patch("grafo_0.nodos.aplicar_corr_diag.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=_make_tracer()),
        patch("grafo_0.observabilidad.metricas.grafo_tokens_total"),
    ):
        mock_ws.broadcast = AsyncMock()
        with pytest.raises(ValueError, match="LLM error"):
            await aplicar_corr_diag(_estado())
