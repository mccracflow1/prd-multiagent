"""Unit tests for grafo_3.herramientas.mcp_plan."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _make_tracer():
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


class TestCrearPlan:
    @pytest.mark.asyncio
    async def test_returns_dict_from_mcp(self):
        tracer = _make_tracer()
        expected = {"id": "plan-1", "feature_id": "feat-1"}
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_plan import crear_plan
            result = await crear_plan.__wrapped__("feat-1", {"comp": []}, 10)
        assert result == expected

    @pytest.mark.asyncio
    async def test_call_tool_with_correct_args(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={"id": "p1"})
            from grafo_3.herramientas.mcp_plan import crear_plan
            await crear_plan.__wrapped__("feat-1", {"comps": []}, 5)
            tool_name, args = mock_client.call_tool.call_args[0]
        assert tool_name == "plan_crear"
        assert args["feature_id"] == "feat-1"
        assert args["total_hus_estimadas"] == 5

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_plan import crear_plan
            with pytest.raises(RuntimeError):
                await crear_plan.__wrapped__("feat-1", {}, 0)


class TestLeerPlan:
    @pytest.mark.asyncio
    async def test_returns_plan_dict(self):
        tracer = _make_tracer()
        expected = {"id": "plan-1"}
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_plan import leer_plan
            result = await leer_plan.__wrapped__("feat-1")
        assert result == expected

    @pytest.mark.asyncio
    async def test_returns_none_when_empty(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=None)
            from grafo_3.herramientas.mcp_plan import leer_plan
            result = await leer_plan.__wrapped__("feat-1")
        assert result is None

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_plan import leer_plan
            with pytest.raises(RuntimeError):
                await leer_plan.__wrapped__("feat-1")


class TestAprobarPlan:
    @pytest.mark.asyncio
    async def test_returns_updated_plan(self):
        tracer = _make_tracer()
        expected = {"id": "plan-1", "estado": "APROBADO"}
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_plan import aprobar_plan
            result = await aprobar_plan.__wrapped__("plan-1", aprobado_por="po@test.com")
        assert result == expected

    @pytest.mark.asyncio
    async def test_sends_aprobado_por_when_provided(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={})
            from grafo_3.herramientas.mcp_plan import aprobar_plan
            await aprobar_plan.__wrapped__("plan-1", aprobado_por="po@test.com")
            _, args = mock_client.call_tool.call_args[0]
        assert args.get("aprobado_por") == "po@test.com"

    @pytest.mark.asyncio
    async def test_omits_aprobado_por_when_none(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_plan.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_plan.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={})
            from grafo_3.herramientas.mcp_plan import aprobar_plan
            await aprobar_plan.__wrapped__("plan-1")
            _, args = mock_client.call_tool.call_args[0]
        assert "aprobado_por" not in args
