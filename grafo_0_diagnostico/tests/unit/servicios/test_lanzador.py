"""Unit tests for grafo_0.servicios.lanzador."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# set_graph / get_graph
# ---------------------------------------------------------------------------

def test_set_and_get_graph():
    import grafo_0.servicios.lanzador as lanzador

    mock_graph = MagicMock()
    lanzador.set_graph(mock_graph)
    assert lanzador.get_graph() is mock_graph


def test_get_graph_raises_when_not_set():
    import grafo_0.servicios.lanzador as lanzador

    lanzador._compiled_graph = None
    with pytest.raises(RuntimeError, match="no inicializado"):
        lanzador.get_graph()


# ---------------------------------------------------------------------------
# lanzar_grafo_0
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_lanzar_grafo_0_creates_task():
    import asyncio

    import grafo_0.servicios.lanzador as lanzador

    mock_graph = MagicMock()

    async def _fake_ejecutar(**kwargs):
        pass

    lanzador.set_graph(mock_graph)

    with patch.object(lanzador, "_ejecutar_grafo", return_value=_fake_ejecutar()):
        task = lanzador.lanzar_grafo_0(feature_id="feat-1")
        assert isinstance(task, asyncio.Task)
        await task  # Let it complete cleanly


# ---------------------------------------------------------------------------
# _procesar_evento_langgraph
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_procesar_evento_ignorado_when_not_chat_stream():
    from grafo_0.servicios.lanzador import _procesar_evento_langgraph

    # Non chat model stream event should be ignored (no broadcast call)
    event = {"event": "on_chain_start", "metadata": {"langgraph_node": "leer_contexto"}, "data": {}}

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with patch("grafo_0.servicios.lanzador.ws_manager", mock_ws):
        await _procesar_evento_langgraph("feat-1", event)

    mock_ws.broadcast.assert_not_called()


@pytest.mark.asyncio
async def test_procesar_evento_emits_analizando_for_chat_stream_token():
    from grafo_0.servicios.lanzador import _procesar_evento_langgraph

    chunk = MagicMock()
    chunk.content = "hello"
    event = {
        "event": "on_chat_model_stream",
        "metadata": {"langgraph_node": "analizar_idea"},
        "data": {"chunk": chunk},
    }

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()
    mock_evento = MagicMock()

    with (
        patch("grafo_0.servicios.lanzador.ws_manager", mock_ws),
        patch("grafo_0.servicios.lanzador.build_evento", return_value=mock_evento),
    ):
        await _procesar_evento_langgraph("feat-1", event)

    mock_ws.broadcast.assert_awaited_once_with("feat-1", mock_evento)


@pytest.mark.asyncio
async def test_procesar_evento_skips_empty_token():
    from grafo_0.servicios.lanzador import _procesar_evento_langgraph

    chunk = MagicMock()
    chunk.content = ""  # empty token
    event = {
        "event": "on_chat_model_stream",
        "metadata": {"langgraph_node": "analizar_idea"},
        "data": {"chunk": chunk},
    }

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with patch("grafo_0.servicios.lanzador.ws_manager", mock_ws):
        await _procesar_evento_langgraph("feat-1", event)

    mock_ws.broadcast.assert_not_called()


# ---------------------------------------------------------------------------
# reanudar_grafo_0
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_reanudar_grafo_0_streams_events():
    import grafo_0.servicios.lanzador as lanzador

    async def _fake_stream(*args, **kwargs):
        yield {"event": "on_chain_start", "metadata": {}, "data": {}}

    mock_graph = MagicMock()
    mock_graph.astream_events = _fake_stream
    lanzador.set_graph(mock_graph)

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.servicios.lanzador.grafo_duracion_segundos", mock_metric):
        await lanzador.reanudar_grafo_0("feat-1", "int-1", {"tipo": "CONFIRMACION", "payload": {}})

    mock_metric.labels.assert_called()


@pytest.mark.asyncio
async def test_reanudar_grafo_0_emits_grafo_error_on_exception():
    import grafo_0.servicios.lanzador as lanzador

    async def _bad_stream(*args, **kwargs):
        raise RuntimeError("graph exploded")
        yield  # make it a generator

    mock_graph = MagicMock()
    mock_graph.astream_events = _bad_stream
    lanzador.set_graph(mock_graph)

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()
    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()
    mock_evento = MagicMock()

    with (
        patch("grafo_0.servicios.lanzador.ws_manager", mock_ws),
        patch("grafo_0.servicios.lanzador.grafo_duracion_segundos", mock_metric),
        patch("grafo_0.servicios.lanzador.build_evento", return_value=mock_evento),
    ):
        await lanzador.reanudar_grafo_0("feat-1", "int-1", {"tipo": "CONFIRMACION", "payload": {}})

    mock_ws.broadcast.assert_awaited_once_with("feat-1", mock_evento)
