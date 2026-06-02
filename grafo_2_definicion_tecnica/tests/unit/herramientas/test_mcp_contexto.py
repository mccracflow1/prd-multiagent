"""Tests for grafo_2.herramientas.mcp_contexto."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.herramientas.mcp_contexto as mod


def _patch_tracer(t: MagicMock):
    return patch("grafo_2.herramientas.mcp_contexto.get_tracer", return_value=t)


def _patch_mcp(m: AsyncMock):
    return patch("grafo_2.herramientas.mcp_contexto.mcp_client.call_tool", m)


@pytest.fixture()
def span() -> MagicMock:
    s = MagicMock()
    s.__enter__ = MagicMock(return_value=s)
    s.__exit__ = MagicMock(return_value=False)
    return s


@pytest.fixture()
def tracer(span: MagicMock) -> MagicMock:
    t = MagicMock()
    t.start_as_current_span.return_value = span
    return t


class TestUpsertContextoTecnico:
    async def test_returns_dict_on_success(self, tracer: MagicMock) -> None:
        ctx = {"componentesTecnicos": [{"nombre": "API"}]}
        mock_call = AsyncMock(return_value={"id": "ctx-1"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.upsert_contexto_tecnico("feat-x", ctx)
        assert result == {"id": "ctx-1"}

    async def test_passes_correct_args(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "ctx-1"})
        ctx = {"nfrs": []}
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.upsert_contexto_tecnico("feat-abc", ctx)
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["grafo_id"] == "GRAFO_2"
        assert args["feature_id"] == "feat-abc"
        assert args["contenido"] == ctx

    async def test_returns_none_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.upsert_contexto_tecnico("feat-x", {})
        assert result is None


class TestLeerContextoTecnico:
    async def test_returns_contenido_dict(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"contenido": {"nfrs": [{"valor": 200}]}})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_contexto_tecnico("feat-x")
        assert result == {"nfrs": [{"valor": 200}]}

    async def test_returns_raw_dict_if_no_contenido_key(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"nfrs": [], "adrs": []})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_contexto_tecnico("feat-x")
        # contenido = result.get("contenido") → None → falls back to result itself
        assert "nfrs" in result

    async def test_returns_empty_dict_if_result_is_none(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_contexto_tecnico("feat-x")
        assert result == {}

    async def test_returns_empty_dict_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_contexto_tecnico("feat-x")
        assert result == {}
