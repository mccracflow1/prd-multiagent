"""Unit tests for grafo_4.herramientas.mcp_plan."""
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


class TestLeerPlan:
    @pytest.mark.asyncio
    async def test_returns_dict(self):
        from grafo_4.herramientas.mcp_plan import leer_plan
        with (
            patch("grafo_4.herramientas.mcp_plan.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_plan.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"id": "plan-1", "componentes_desarrollo": {"componentes": []}})
            result = await leer_plan.__wrapped__("feat-1")
        assert result["id"] == "plan-1"

    @pytest.mark.asyncio
    async def test_returns_none_when_empty(self):
        from grafo_4.herramientas.mcp_plan import leer_plan
        with (
            patch("grafo_4.herramientas.mcp_plan.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_plan.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value=None)
            result = await leer_plan.__wrapped__("feat-1")
        assert result is None

    @pytest.mark.asyncio
    async def test_raises_on_error(self):
        from grafo_4.herramientas.mcp_plan import leer_plan
        with (
            patch("grafo_4.herramientas.mcp_plan.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_plan.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            with pytest.raises(RuntimeError):
                await leer_plan.__wrapped__("feat-1")
