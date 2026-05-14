"""Unit tests for grafo_4.servicios.lanzador."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def aiter(items):
    async def _gen():
        for item in items:
            yield item
    return _gen()


class TestGetSetGraph:
    def test_set_and_get(self):
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            from grafo_4.servicios.lanzador import set_graph, get_graph
            fake = MagicMock()
            set_graph(fake)
            assert get_graph() is fake
        finally:
            mod._compiled_graph = orig

    def test_get_raises_when_none(self):
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = None
            from grafo_4.servicios.lanzador import get_graph
            with pytest.raises(RuntimeError, match="Grafo 4 no inicializado"):
                get_graph()
        finally:
            mod._compiled_graph = orig


class TestLanzarPrd:
    @pytest.mark.asyncio
    async def test_returns_prd_id_and_task(self):
        with patch("grafo_4.servicios.lanzador._ejecutar_grafo", new_callable=AsyncMock):
            from grafo_4.servicios.lanzador import lanzar_prd
            prd_id, task = lanzar_prd("feat-1", ["hu-1"])
        assert isinstance(prd_id, str)
        assert isinstance(task, asyncio.Task)
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass

    @pytest.mark.asyncio
    async def test_accepts_explicit_prd_id(self):
        with patch("grafo_4.servicios.lanzador._ejecutar_grafo", new_callable=AsyncMock):
            from grafo_4.servicios.lanzador import lanzar_prd
            prd_id, task = lanzar_prd("feat-1", ["hu-1"], prd_id="explicit-prd")
        assert prd_id == "explicit-prd"
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass


class TestEjecutarGrafo:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=aiter([]))
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_4.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_4.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
                patch("grafo_4.servicios.lanzador.estado_inicial", return_value={}),
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_4.servicios.lanzador import _ejecutar_grafo
                await _ejecutar_grafo("prd-1", "feat-1", ["hu-1"])
        finally:
            mod._compiled_graph = orig
        assert mock_ws.broadcast.called

    @pytest.mark.asyncio
    async def test_error_path(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(side_effect=RuntimeError("fail"))
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_4.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_4.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
                patch("grafo_4.servicios.lanzador.estado_inicial", return_value={}),
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_4.servicios.lanzador import _ejecutar_grafo
                await _ejecutar_grafo("prd-1", "feat-1", ["hu-1"])
        finally:
            mod._compiled_graph = orig
        assert mock_ws.broadcast.call_count >= 2


class TestContinuarPrd:
    @pytest.mark.asyncio
    async def test_creates_task(self):
        with patch("grafo_4.servicios.lanzador._continuar_desde_checkpoint", new_callable=AsyncMock):
            from grafo_4.servicios.lanzador import continuar_prd
            task = continuar_prd("prd-1")
        assert isinstance(task, asyncio.Task)
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass

    @pytest.mark.asyncio
    async def test_continuar_happy(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=aiter([]))
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_4.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_4.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_4.servicios.lanzador import _continuar_desde_checkpoint
                await _continuar_desde_checkpoint("prd-1")
        finally:
            mod._compiled_graph = orig


class TestReanudarPrd:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(return_value=aiter([]))
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_4.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_4.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_4.servicios.lanzador import reanudar_prd
                await reanudar_prd("prd-1", "int-1", {"tipo": "APROBADO"})
        finally:
            mod._compiled_graph = orig

    @pytest.mark.asyncio
    async def test_error_broadcasts(self):
        fake_graph = MagicMock()
        fake_graph.astream_events = MagicMock(side_effect=RuntimeError("fail"))
        import grafo_4.servicios.lanzador as mod
        orig = mod._compiled_graph
        try:
            mod._compiled_graph = fake_graph
            with (
                patch("grafo_4.servicios.lanzador.ws_manager") as mock_ws,
                patch("grafo_4.servicios.lanzador.grafo_duracion_segundos") as mock_metric,
            ):
                mock_ws.broadcast = AsyncMock()
                mock_metric.labels.return_value.observe = MagicMock()
                from grafo_4.servicios.lanzador import reanudar_prd
                await reanudar_prd("prd-1", "int-1", {"tipo": "APROBADO"})
        finally:
            mod._compiled_graph = orig
        assert mock_ws.broadcast.called


class TestProcesarEventoLanggraph:
    @pytest.mark.asyncio
    async def test_noop(self):
        """_procesar_evento_langgraph is a no-op in grafo_4."""
        from grafo_4.servicios.lanzador import _procesar_evento_langgraph
        await _procesar_evento_langgraph("prd-1", {"event": "on_chain_end"})
