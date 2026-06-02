"""Unit tests for grafo_3.herramientas.mcp_hu."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_tracer():
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


# ---------------------------------------------------------------------------
# limpiar_hus_plan
# ---------------------------------------------------------------------------

class TestLimpiarHusPlan:
    @pytest.mark.asyncio
    async def test_returns_eliminadas_from_dict(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={"eliminadas": 5})
            from grafo_3.herramientas.mcp_hu import limpiar_hus_plan
            result = await limpiar_hus_plan.__wrapped__("plan-1")
        assert result == 5

    @pytest.mark.asyncio
    async def test_returns_zero_when_not_dict(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value="ok")
            from grafo_3.herramientas.mcp_hu import limpiar_hus_plan
            result = await limpiar_hus_plan.__wrapped__("plan-1")
        assert result == 0

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("boom"))
            from grafo_3.herramientas.mcp_hu import limpiar_hus_plan
            with pytest.raises(RuntimeError, match="boom"):
                await limpiar_hus_plan.__wrapped__("plan-1")


# ---------------------------------------------------------------------------
# crear_hus_batch
# ---------------------------------------------------------------------------

class TestCrearHusBatch:
    @pytest.mark.asyncio
    async def test_returns_list(self):
        tracer = _make_tracer()
        historias = [{"titulo": "HU-1"}]
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=[{"id": "hu-1"}])
            from grafo_3.herramientas.mcp_hu import crear_hus_batch
            result = await crear_hus_batch.__wrapped__("plan-1", historias)
        assert result == [{"id": "hu-1"}]

    @pytest.mark.asyncio
    async def test_returns_empty_when_not_list(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=None)
            from grafo_3.herramientas.mcp_hu import crear_hus_batch
            result = await crear_hus_batch.__wrapped__("plan-1", [])
        assert result == []

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=ValueError("err"))
            from grafo_3.herramientas.mcp_hu import crear_hus_batch
            with pytest.raises(ValueError):
                await crear_hus_batch.__wrapped__("plan-1", [])


# ---------------------------------------------------------------------------
# leer_hus
# ---------------------------------------------------------------------------

class TestLeerHus:
    @pytest.mark.asyncio
    async def test_returns_list_by_plan(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=[{"id": "hu-1"}])
            from grafo_3.herramientas.mcp_hu import leer_hus
            result = await leer_hus.__wrapped__(plan_desarrollo_id="plan-1")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_returns_empty_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_hu import leer_hus
            result = await leer_hus.__wrapped__(plan_desarrollo_id="plan-1")
        assert result == []


# ---------------------------------------------------------------------------
# actualizar_hu
# ---------------------------------------------------------------------------

class TestActualizarHu:
    @pytest.mark.asyncio
    async def test_returns_result(self):
        tracer = _make_tracer()
        expected = {"id": "hu-1", "estado": "APROBADA"}
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_hu import actualizar_hu
            result = await actualizar_hu.__wrapped__("hu-1", estado="APROBADA")
        assert result == expected

    @pytest.mark.asyncio
    async def test_only_sends_provided_fields(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={})
            from grafo_3.herramientas.mcp_hu import actualizar_hu
            await actualizar_hu.__wrapped__("hu-1", titulo="Nuevo título")
            call_args = mock_client.call_tool.call_args[0][1]
        assert "titulo" in call_args
        assert "descripcion" not in call_args

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("err"))
            from grafo_3.herramientas.mcp_hu import actualizar_hu
            with pytest.raises(RuntimeError):
                await actualizar_hu.__wrapped__("hu-1")


# ---------------------------------------------------------------------------
# leer_criterios
# ---------------------------------------------------------------------------

class TestLeerCriterios:
    @pytest.mark.asyncio
    async def test_returns_list(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=[{"escenario": "happy path"}])
            from grafo_3.herramientas.mcp_hu import leer_criterios
            result = await leer_criterios.__wrapped__("hu-1")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_returns_empty_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_hu.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_hu.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_hu import leer_criterios
            result = await leer_criterios.__wrapped__("hu-1")
        assert result == []
