"""Unit tests for grafo_3.nodos.persistir_plan."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "plan_desarrollo": {"componentes": []},
        "total_hus_estimadas": 5,
    }
    base.update(kwargs)
    return base


class TestPersistirPlan:
    @pytest.mark.asyncio
    async def test_returns_plan_id_and_interrupt_id(self):
        with (
            patch("grafo_3.nodos.persistir_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_plan.crear_plan", new_callable=AsyncMock, return_value={"id": "plan-99"}),
            patch("grafo_3.nodos.persistir_plan.crear_interrupt", new_callable=AsyncMock, return_value="int-1"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_plan import persistir_plan
            result = await persistir_plan(_estado())

        assert result["plan_id"] == "plan-99"
        assert result["interrupt_id_plan"] == "int-1"

    @pytest.mark.asyncio
    async def test_continues_when_crear_plan_fails(self):
        with (
            patch("grafo_3.nodos.persistir_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_plan.crear_plan", new_callable=AsyncMock, side_effect=RuntimeError("mcp down")),
            patch("grafo_3.nodos.persistir_plan.crear_interrupt", new_callable=AsyncMock, return_value="int-1"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_plan import persistir_plan
            result = await persistir_plan(_estado())

        # plan_id is None but interrupt is still created
        assert result["plan_id"] is None
        assert result["interrupt_id_plan"] == "int-1"

    @pytest.mark.asyncio
    async def test_broadcasts_plan_revision_interrupt(self):
        with (
            patch("grafo_3.nodos.persistir_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_plan.crear_plan", new_callable=AsyncMock, return_value={"id": "p1"}),
            patch("grafo_3.nodos.persistir_plan.crear_interrupt", new_callable=AsyncMock, return_value="int-1"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_plan import persistir_plan
            await persistir_plan(_estado())

        assert mock_ws.broadcast.call_count >= 2
