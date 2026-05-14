"""Unit tests for grafo_1.servicios.lanzador."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.servicios import lanzador as lanzador_mod
from grafo_1.servicios.lanzador import (
    _ejecutar_grafo,
    _procesar_evento_langgraph,
    get_graph,
    reanudar_grafo_1,
    set_graph,
)


# ---------------------------------------------------------------------------
# set_graph / get_graph
# ---------------------------------------------------------------------------

class TestSetGetGraph:
    def test_set_and_get_graph(self):
        fake_graph = MagicMock()
        set_graph(fake_graph)
        assert get_graph() is fake_graph

    def test_get_graph_raises_when_none(self):
        # Reset to None
        lanzador_mod._compiled_graph = None
        with pytest.raises(RuntimeError, match="no inicializado"):
            get_graph()

    def teardown_method(self):
        lanzador_mod._compiled_graph = None


# ---------------------------------------------------------------------------
# _procesar_evento_langgraph
# ---------------------------------------------------------------------------

class TestProcesarEventoLanggraph:
    @pytest.mark.asyncio
    async def test_broadcasts_token_on_chat_model_stream(self):
        chunk = MagicMock()
        chunk.content = "token-text"
        event = {
            "event": "on_chat_model_stream",
            "metadata": {"langgraph_node": "sub_critico"},
            "data": {"chunk": chunk},
        }

        with patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await _procesar_evento_langgraph("feat-lz", event)

        mock_ws.broadcast.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_ignores_non_stream_events(self):
        event = {"event": "on_chain_start", "metadata": {}, "data": {}}

        with patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await _procesar_evento_langgraph("feat-lz", event)

        mock_ws.broadcast.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_ignores_empty_token(self):
        chunk = MagicMock()
        chunk.content = ""
        event = {
            "event": "on_chat_model_stream",
            "metadata": {},
            "data": {"chunk": chunk},
        }

        with patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await _procesar_evento_langgraph("feat-lz", event)

        mock_ws.broadcast.assert_not_awaited()


# ---------------------------------------------------------------------------
# _ejecutar_grafo
# ---------------------------------------------------------------------------

class TestEjecutarGrafo:
    @pytest.mark.asyncio
    async def test_happy_path_iterates_events_and_broadcasts_inicio(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=self._aiter([]))
        set_graph(fake_graph)

        with (
            patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws,
            patch("grafo_1.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            await _ejecutar_grafo("feat-exec", "proj-1")

        # Broadcasts at least GRAFO_INICIADO
        assert mock_ws.broadcast.await_count >= 1

    @pytest.mark.asyncio
    async def test_exception_broadcasts_grafo_error(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=self._aiter_raise(RuntimeError("crash")))
        set_graph(fake_graph)

        with (
            patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws,
            patch("grafo_1.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            await _ejecutar_grafo("feat-exec-err")

        # Should have broadcast GRAFO_INICIADO + GRAFO_ERROR
        assert mock_ws.broadcast.await_count >= 2

    @staticmethod
    async def _aiter(items):
        for item in items:
            yield item

    @staticmethod
    async def _aiter_raise(exc):
        raise exc
        yield  # make it a generator


# ---------------------------------------------------------------------------
# reanudar_grafo_1
# ---------------------------------------------------------------------------

class TestReanudarGrafo1:
    @pytest.mark.asyncio
    async def test_happy_path_streams_events(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=TestEjecutarGrafo._aiter([]))
        set_graph(fake_graph)

        with (
            patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws,
            patch("grafo_1.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            await reanudar_grafo_1(
                feature_id="feat-r",
                interrupt_id="int-r-1",
                respuesta={"tipo": "RESPUESTA_TANDA", "payload": {}},
            )

        mock_metric.labels.assert_called()

    @pytest.mark.asyncio
    async def test_exception_broadcasts_error(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(
            return_value=TestEjecutarGrafo._aiter_raise(RuntimeError("resume fail"))
        )
        set_graph(fake_graph)

        with (
            patch("grafo_1.servicios.lanzador.ws_manager") as mock_ws,
            patch("grafo_1.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            await reanudar_grafo_1("feat-r-err", "int-r-2", {"tipo": "CONFIRMAR_CIERRE", "payload": {}})

        mock_ws.broadcast.assert_awaited_once()

    def teardown_method(self):
        lanzador_mod._compiled_graph = None
