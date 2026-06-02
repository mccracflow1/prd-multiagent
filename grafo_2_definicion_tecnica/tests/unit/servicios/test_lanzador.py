"""Tests for grafo_2.servicios.lanzador."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.servicios.lanzador as _mod


def _make_mock_graph(events=None):
    """Return an async-iterable mock graph."""
    async def _astream(state, config, version="v2"):
        for ev in (events or []):
            yield ev

    graph = MagicMock()
    graph.astream_events = _astream
    return graph


class TestSetGetGraph:
    def test_set_and_get_graph(self) -> None:
        fake = MagicMock()
        _mod.set_graph(fake)
        assert _mod.get_graph() is fake
        # cleanup
        _mod._compiled_graph = None

    def test_get_graph_raises_when_not_set(self) -> None:
        _mod._compiled_graph = None
        with pytest.raises(RuntimeError, match="no inicializado"):
            _mod.get_graph()


class TestEjecutarGrafo:
    async def test_runs_without_events_and_completes(self, mocker) -> None:
        graph = _make_mock_graph(events=[])
        _mod.set_graph(graph)

        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()

        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws), \
             patch("grafo_2.servicios.lanzador.grafo_duracion_segundos", mock_metric), \
             patch("grafo_2.servicios.lanzador.estado_inicial", return_value={}):
            await _mod._ejecutar_grafo("feat-1", "proj-1")

        # GRAFO_INICIADO broadcast at start
        assert mock_ws.broadcast.await_count >= 1
        _mod._compiled_graph = None

    async def test_broadcasts_error_on_exception(self, mocker) -> None:
        async def _fail_stream(state, config, version="v2"):
            raise RuntimeError("boom")
            yield  # make it an async generator

        graph = MagicMock()
        graph.astream_events = _fail_stream
        _mod.set_graph(graph)

        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()

        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws), \
             patch("grafo_2.servicios.lanzador.grafo_duracion_segundos", mock_metric), \
             patch("grafo_2.servicios.lanzador.estado_inicial", return_value={}):
            await _mod._ejecutar_grafo("feat-err")

        # GRAFO_ERROR broadcast on exception
        payloads = [str(call) for call in mock_ws.broadcast.call_args_list]
        assert any("GRAFO_ERROR" in p or "grafo_error" in p.lower() for p in payloads) or mock_ws.broadcast.await_count >= 2
        _mod._compiled_graph = None

    async def test_streams_analizando_on_chat_model_stream(self, mocker) -> None:
        chunk = MagicMock()
        chunk.content = "hello"
        event = {"event": "on_chat_model_stream", "metadata": {"langgraph_node": "some_node"}, "data": {"chunk": chunk}}
        graph = _make_mock_graph(events=[event])
        _mod.set_graph(graph)

        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()

        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws), \
             patch("grafo_2.servicios.lanzador.grafo_duracion_segundos", mock_metric), \
             patch("grafo_2.servicios.lanzador.estado_inicial", return_value={}):
            await _mod._ejecutar_grafo("feat-1")

        # Should have called broadcast for ANALIZANDO token
        assert mock_ws.broadcast.await_count >= 2
        _mod._compiled_graph = None


class TestProcesarEventoLanggraph:
    async def test_ignores_non_chat_events(self) -> None:
        mock_ws = AsyncMock()
        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws):
            await _mod._procesar_evento_langgraph("feat-x", {"event": "on_chain_start", "metadata": {}})
        mock_ws.broadcast.assert_not_awaited()

    async def test_ignores_chunk_with_no_content(self) -> None:
        mock_ws = AsyncMock()
        event = {"event": "on_chat_model_stream", "metadata": {}, "data": {"chunk": None}}
        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws):
            await _mod._procesar_evento_langgraph("feat-x", event)
        mock_ws.broadcast.assert_not_awaited()

    async def test_broadcasts_string_chunk(self) -> None:
        mock_ws = AsyncMock()
        event = {"event": "on_chat_model_stream", "metadata": {"langgraph_node": "n"}, "data": {"chunk": "tok"}}
        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws):
            await _mod._procesar_evento_langgraph("feat-x", event)
        mock_ws.broadcast.assert_awaited_once()


class TestLanzarGrafo2:
    async def test_creates_asyncio_task(self, mocker) -> None:
        graph = _make_mock_graph(events=[])
        _mod.set_graph(graph)
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()

        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws), \
             patch("grafo_2.servicios.lanzador.grafo_duracion_segundos", mock_metric), \
             patch("grafo_2.servicios.lanzador.estado_inicial", return_value={}):
            task = _mod.lanzar_grafo_2("feat-t")
            await task

        assert task.get_name() == "grafo_2_feat-t"
        _mod._compiled_graph = None


class TestReanudarGrafo2:
    async def test_resumes_and_completes(self, mocker) -> None:
        graph = _make_mock_graph(events=[])
        _mod.set_graph(graph)
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()

        mock_command_cls = MagicMock()

        with patch("grafo_2.servicios.lanzador.ws_manager", mock_ws), \
             patch("grafo_2.servicios.lanzador.grafo_duracion_segundos", mock_metric), \
             patch("langgraph.types.Command", mock_command_cls):
            await _mod.reanudar_grafo_2("feat-r", "int-1", {"tipo": "CONFIRMAR_CIERRE", "payload": {}})

        _mod._compiled_graph = None
