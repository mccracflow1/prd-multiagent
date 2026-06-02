"""Tests for grafo_4.nodos.sub_redactor."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _estado(extra: dict | None = None) -> dict:
    base = {
        "prd_id": "prd-red-1",
        "feature_id": "feat-abcdef12",
        "secciones_prd": {"SUB_BACKEND": "## Backend\nEndpoints aquí"},
        "mapa_conflictos": {"detectados": [], "resueltos": []},
        "hus_seleccionadas": [{"id": "HU-1", "titulo": "Login"}],
    }
    if extra:
        base.update(extra)
    return base


def _mock_llm_response(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    return resp


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_sub_redactor_happy_path(mocker):
    """LLM returns markdown → stored in prd_markdown, WS event broadcast."""
    markdown = "# PRD\n\nContenido completo"
    mock_llm = mocker.AsyncMock(return_value=_mock_llm_response(markdown))
    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=mock_llm),
    )
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.sub_redactor import sub_redactor
    result = await sub_redactor(_estado())

    assert result["prd_markdown"] == markdown
    assert mock_broadcast.called


@pytest.mark.asyncio
async def test_sub_redactor_strips_whitespace(mocker):
    """LLM response content is stripped."""
    markdown = "   # PRD\n\nContenido   "
    mock_llm = mocker.AsyncMock(return_value=_mock_llm_response(markdown))
    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=mock_llm),
    )
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.sub_redactor import sub_redactor
    result = await sub_redactor(_estado())

    assert result["prd_markdown"] == markdown.strip()


@pytest.mark.asyncio
async def test_sub_redactor_broadcasts_prd_ensamblado(mocker):
    """WS event tipo=PRD_ENSAMBLADO is broadcast."""
    from grafo_4.transporte.evento_ws import TipoEventoWS

    mock_llm = mocker.AsyncMock(return_value=_mock_llm_response("# PRD"))
    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=mock_llm),
    )
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.sub_redactor import sub_redactor
    await sub_redactor(_estado())

    evento = mock_broadcast.call_args[0][1]
    assert evento.tipo_evento == TipoEventoWS.PRD_ENSAMBLADO


# ---------------------------------------------------------------------------
# Fallback on LLM error
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_sub_redactor_fallback_on_llm_error(mocker):
    """LLM raises → fallback markdown built from secciones."""
    mock_llm = mocker.AsyncMock(side_effect=RuntimeError("API down"))
    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=mock_llm),
    )
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    secciones = {"SUB_BACKEND": "## Backend\nContenido", "SUB_QA": "## QA\nPruebas"}
    from grafo_4.nodos.sub_redactor import sub_redactor
    result = await sub_redactor(_estado({"secciones_prd": secciones, "feature_id": "feat-12345678"}))

    md = result["prd_markdown"]
    assert "feat-" in md  # fallback includes feature_id prefix
    assert "Contenido" in md or "Backend" in md


@pytest.mark.asyncio
async def test_sub_redactor_fallback_still_broadcasts(mocker):
    """Even on LLM error, WS event is still broadcast."""
    mock_llm = mocker.AsyncMock(side_effect=RuntimeError("fail"))
    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=mock_llm),
    )
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.sub_redactor import sub_redactor
    await sub_redactor(_estado())

    assert mock_broadcast.called


# ---------------------------------------------------------------------------
# Prompt construction variations
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_sub_redactor_with_notas_reconstruir(mocker):
    """notas_reconstruir is included in the LLM prompt."""
    captured_messages = []

    async def capture(messages):
        captured_messages.extend(messages)
        return _mock_llm_response("# PRD")

    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=capture),
    )
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.sub_redactor import sub_redactor
    await sub_redactor(_estado({"notas_reconstruir": "Reestructurar sección de backend"}))

    human_content = captured_messages[-1].content
    assert "Reestructurar sección de backend" in human_content


@pytest.mark.asyncio
async def test_sub_redactor_with_comentarios_lt(mocker):
    """comentarios_lt is included in the LLM prompt."""
    captured_messages = []

    async def capture(messages):
        captured_messages.extend(messages)
        return _mock_llm_response("# PRD")

    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=capture),
    )
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.sub_redactor import sub_redactor
    await sub_redactor(_estado({"comentarios_lt": {"Backend": "Falta autenticación"}}))

    human_content = captured_messages[-1].content
    assert "Falta autenticación" in human_content


@pytest.mark.asyncio
async def test_sub_redactor_empty_secciones(mocker):
    """Empty secciones_prd → fallback produces minimal header."""
    mock_llm = mocker.AsyncMock(return_value=_mock_llm_response("# PRD vacio"))
    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=mock_llm),
    )
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.sub_redactor import sub_redactor
    result = await sub_redactor(_estado({"secciones_prd": {}}))

    assert "prd_markdown" in result


@pytest.mark.asyncio
async def test_sub_redactor_hus_seleccionadas_in_prompt(mocker):
    """hus_seleccionadas are listed in the prompt."""
    captured_messages = []

    async def capture(messages):
        captured_messages.extend(messages)
        return _mock_llm_response("# PRD")

    mocker.patch(
        "grafo_4.nodos.sub_redactor.AzureChatOpenAI",
        return_value=MagicMock(ainvoke=capture),
    )
    mocker.patch("grafo_4.nodos.sub_redactor.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.sub_redactor import sub_redactor
    hus = [{"id": "HU-42", "titulo": "Gestión de pagos"}]
    await sub_redactor(_estado({"hus_seleccionadas": hus}))

    human_content = captured_messages[-1].content
    assert "HU-42" in human_content
    assert "Gestión de pagos" in human_content
