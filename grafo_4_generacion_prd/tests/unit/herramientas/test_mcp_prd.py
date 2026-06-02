"""Unit tests for grafo_4.herramientas.mcp_prd."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _mock_tracer():
    mock_span = MagicMock()
    mock_span.__enter__ = MagicMock(return_value=mock_span)
    mock_span.__exit__ = MagicMock(return_value=False)
    mock_tracer = MagicMock()
    mock_tracer.start_as_current_span.return_value = mock_span
    return mock_tracer


class TestPrdCrear:
    @pytest.mark.asyncio
    async def test_returns_dict(self):
        from grafo_4.herramientas.mcp_prd import prd_crear
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"id": "prd-1", "estado": "GENERANDO"})
            result = await prd_crear.__wrapped__("prd-1", "feat-1", ["hu-1"], "PRD title")
        assert result["id"] == "prd-1"

    @pytest.mark.asyncio
    async def test_non_dict_result_returns_empty(self):
        from grafo_4.herramientas.mcp_prd import prd_crear
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value=None)
            result = await prd_crear.__wrapped__("prd-1", "feat-1", [], "title")
        assert result == {}

    @pytest.mark.asyncio
    async def test_raises_on_error(self):
        from grafo_4.herramientas.mcp_prd import prd_crear
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            with pytest.raises(RuntimeError):
                await prd_crear.__wrapped__("prd-1", "feat-1", [], "title")


class TestPrdActualizar:
    @pytest.mark.asyncio
    async def test_with_all_params(self):
        from grafo_4.herramientas.mcp_prd import prd_actualizar
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"id": "prd-1"})
            result = await prd_actualizar.__wrapped__(
                "prd-1",
                contenido_markdown="# PRD",
                conflictos={"detectados": []},
                estado="APROBADO",
            )
        assert result["id"] == "prd-1"

    @pytest.mark.asyncio
    async def test_partial_params(self):
        from grafo_4.herramientas.mcp_prd import prd_actualizar
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={})
            result = await prd_actualizar.__wrapped__("prd-1", estado="GENERANDO")
        assert result == {}


class TestPrdLeerPorFeature:
    @pytest.mark.asyncio
    async def test_returns_list(self):
        from grafo_4.herramientas.mcp_prd import prd_leer_por_feature
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value=[{"id": "prd-1"}])
            result = await prd_leer_por_feature.__wrapped__("feat-1")
        assert result == [{"id": "prd-1"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty(self):
        from grafo_4.herramientas.mcp_prd import prd_leer_por_feature
        with (
            patch("grafo_4.herramientas.mcp_prd.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_prd.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            result = await prd_leer_por_feature.__wrapped__("feat-1")
        assert result == []
