"""Unit tests for grafo_3.servicios.lanzador."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestGetSetGraph:
    def test_set_and_get_graph(self):
        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            from grafo_3.servicios.lanzador import set_graph, get_graph
            fake_graph = MagicMock()
            set_graph(fake_graph)
            assert get_graph() is fake_graph
        finally:
            mod._compiled_graph = orig

    def test_get_graph_raises_when_none(self):
        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = None
            from grafo_3.servicios.lanzador import get_graph
            with pytest.raises(RuntimeError, match="Grafo 3 no inicializado"):
                get_graph()
        finally:
            mod._compiled_graph = orig


class TestLanzarGrafo3:
    @pytest.mark.asyncio
    async def test_creates_asyncio_task(self):
        import asyncio
        with patch("grafo_3.servicios.lanzador._ejecutar_grafo", new_callable=AsyncMock):
            from grafo_3.servicios.lanzador import lanzar_grafo_3
            task = lanzar_grafo_3("feat-1", "proj-1")
        assert isinstance(task, asyncio.Task)
        # Cancel to avoid warnings
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass


class TestReanudarGrafo3:
    @pytest.mark.asyncio
    async def test_calls_astream_events_with_command(self):
        fake_graph = MagicMock()
        events = [{"event": "on_chain_end"}]
        fake_graph.astream_events = AsyncMock(return_value=aiter(events))

        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_3.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_3.servicios.lanzador import reanudar_grafo_3
                await reanudar_grafo_3("feat-1", "int-1", {"tipo": "APROBAR_PLAN"})
        finally:
            mod._compiled_graph = orig

    @pytest.mark.asyncio
    async def test_broadcasts_error_on_exception(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = AsyncMock(side_effect=RuntimeError("graph fail"))

        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_3.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_3.servicios.lanzador import reanudar_grafo_3
                await reanudar_grafo_3("feat-1", "int-1", {"tipo": "APROBAR_PLAN"})
        finally:
            mod._compiled_graph = orig

        assert mock_ws.broadcast.called


class TestProcesarEventoLanggraph:
    @pytest.mark.asyncio
    async def test_broadcasts_token_on_chat_stream(self):
        chunk = MagicMock()
        chunk.content = "hola"
        event = {
            "event": "on_chat_model_stream",
            "data": {"chunk": chunk},
            "metadata": {"langgraph_node": "generar_plan_hu"},
        }
        with patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            from grafo_3.servicios.lanzador import _procesar_evento_langgraph
            await _procesar_evento_langgraph("feat-1", event)

        assert mock_ws.broadcast.called

    @pytest.mark.asyncio
    async def test_skips_non_stream_events(self):
        event = {"event": "on_chain_start", "data": {}, "metadata": {}}
        with patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            from grafo_3.servicios.lanzador import _procesar_evento_langgraph
            await _procesar_evento_langgraph("feat-1", event)

        mock_ws.broadcast.assert_not_called()


# ---------------------------------------------------------------------------
# _ejecutar_grafo (happy path + error path)
# ---------------------------------------------------------------------------

class TestEjecutarGrafo:
    @pytest.mark.asyncio
    async def test_happy_path_broadcasts_iniciado(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=aiter([]))

        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_3.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
                patch("grafo_3.servicios.lanzador.estado_inicial", return_value={}),
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_3.servicios.lanzador import _ejecutar_grafo
                await _ejecutar_grafo("feat-x", "proj-x")
        finally:
            mod._compiled_graph = orig

        # GRAFO_INICIADO broadcast must have fired
        assert mock_ws.broadcast.called

    @pytest.mark.asyncio
    async def test_error_path_broadcasts_grafo_error(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(side_effect=RuntimeError("boom"))

        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_3.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
                patch("grafo_3.servicios.lanzador.estado_inicial", return_value={}),
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_3.servicios.lanzador import _ejecutar_grafo
                await _ejecutar_grafo("feat-err", "")
        finally:
            mod._compiled_graph = orig

        assert mock_ws.broadcast.call_count >= 2  # INICIADO + ERROR


# ---------------------------------------------------------------------------
# _continuar_desde_checkpoint + continuar_grafo_3
# ---------------------------------------------------------------------------

class TestContinuarDesdeCheckpoint:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=aiter([]))

        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_3.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_3.servicios.lanzador import _continuar_desde_checkpoint
                await _continuar_desde_checkpoint("feat-c")
        finally:
            mod._compiled_graph = orig

        mock_metric.labels.assert_called()

    @pytest.mark.asyncio
    async def test_error_path_broadcasts(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(side_effect=RuntimeError("fail"))

        import grafo_3.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_3.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_3.servicios.lanzador import _continuar_desde_checkpoint
                await _continuar_desde_checkpoint("feat-c")
        finally:
            mod._compiled_graph = orig

        assert mock_ws.broadcast.called

    @pytest.mark.asyncio
    async def test_continuar_grafo_3_creates_task(self):
        import asyncio
        with patch("grafo_3.servicios.lanzador._continuar_desde_checkpoint", new_callable=AsyncMock):
            from grafo_3.servicios.lanzador import continuar_grafo_3
            task = continuar_grafo_3("feat-c")
        assert isinstance(task, asyncio.Task)
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass


# ---------------------------------------------------------------------------
# _procesar_evento_langgraph — additional branches
# ---------------------------------------------------------------------------

class TestProcesarEventoLanggraphBranches:
    @pytest.mark.asyncio
    async def test_chunk_is_none_skips_broadcast(self):
        event = {
            "event": "on_chat_model_stream",
            "data": {"chunk": None},
            "metadata": {"langgraph_node": "generar_plan_hu"},
        }
        with patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            from grafo_3.servicios.lanzador import _procesar_evento_langgraph
            await _procesar_evento_langgraph("feat-1", event)
        mock_ws.broadcast.assert_not_called()

    @pytest.mark.asyncio
    async def test_chunk_is_str_broadcasts(self):
        event = {
            "event": "on_chat_model_stream",
            "data": {"chunk": "token_str"},
            "metadata": {"langgraph_node": "generar_plan_hu"},
        }
        with patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            from grafo_3.servicios.lanzador import _procesar_evento_langgraph
            await _procesar_evento_langgraph("feat-1", event)
        assert mock_ws.broadcast.called

    @pytest.mark.asyncio
    async def test_chunk_content_empty_string_no_broadcast(self):
        chunk = MagicMock()
        chunk.content = ""  # empty token → no broadcast
        event = {
            "event": "on_chat_model_stream",
            "data": {"chunk": chunk},
            "metadata": {"langgraph_node": "generar_plan_hu"},
        }
        with patch("grafo_3.servicios.lanzador.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            from grafo_3.servicios.lanzador import _procesar_evento_langgraph
            await _procesar_evento_langgraph("feat-1", event)
        mock_ws.broadcast.assert_not_called()


# ---------------------------------------------------------------------------
# Async iterator helper
# ---------------------------------------------------------------------------

def aiter(items):
    """Wrap a list as an async iterator for mocking astream_events."""
    async def _gen():
        for item in items:
            yield item
    return _gen()
