"""Unit tests for grafo_4.herramientas.mcp_hu."""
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


class TestLeerHusPorIds:
    @pytest.mark.asyncio
    async def test_returns_list(self):
        from grafo_4.herramientas.mcp_hu import leer_hus_por_ids
        with (
            patch("grafo_4.herramientas.mcp_hu.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_hu.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value=[{"id": "hu-1"}])
            result = await leer_hus_por_ids.__wrapped__(["hu-1"])
        assert result == [{"id": "hu-1"}]

    @pytest.mark.asyncio
    async def test_non_list_returns_empty(self):
        from grafo_4.herramientas.mcp_hu import leer_hus_por_ids
        with (
            patch("grafo_4.herramientas.mcp_hu.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_hu.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"error": "not found"})
            result = await leer_hus_por_ids.__wrapped__(["hu-x"])
        assert result == []


class TestLeerHusPorFeature:
    @pytest.mark.asyncio
    async def test_returns_list(self):
        from grafo_4.herramientas.mcp_hu import leer_hus_por_feature
        with (
            patch("grafo_4.herramientas.mcp_hu.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_hu.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value=[{"id": "hu-2"}])
            result = await leer_hus_por_feature.__wrapped__("plan-1")
        assert result == [{"id": "hu-2"}]


class TestMarcarHusConPrd:
    @pytest.mark.asyncio
    async def test_calls_for_each_id(self):
        from grafo_4.herramientas.mcp_hu import marcar_hus_con_prd
        with (
            patch("grafo_4.herramientas.mcp_hu.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_hu.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"id": "hu-1", "estado": "CON_PRD"})
            await marcar_hus_con_prd.__wrapped__(["hu-1", "hu-2"])
        assert mc.call_tool.call_count == 2

    @pytest.mark.asyncio
    async def test_error_per_hu_logs_and_continues(self):
        from grafo_4.herramientas.mcp_hu import marcar_hus_con_prd
        calls = []
        async def fake_call(tool, args):
            calls.append(args)
            if args.get("hu_id") == "hu-1":
                raise RuntimeError("fail")
            return {}

        with (
            patch("grafo_4.herramientas.mcp_hu.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_hu.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(side_effect=fake_call)
            # Should not raise - errors are logged per HU
            await marcar_hus_con_prd.__wrapped__(["hu-1", "hu-2"])
        assert len(calls) == 2
