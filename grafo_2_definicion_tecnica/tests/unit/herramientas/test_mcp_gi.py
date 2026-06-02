"""Tests for grafo_2.herramientas.mcp_gi."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.herramientas.mcp_gi as mod


def _patch_tracer(t: MagicMock):
    return patch("grafo_2.herramientas.mcp_gi.get_tracer", return_value=t)


def _patch_mcp(m: AsyncMock):
    return patch("grafo_2.herramientas.mcp_gi.mcp_client.call_tool", m)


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


class TestLeerGiBorrador:
    async def test_returns_dict_on_success(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"contenido": {"titulo": "Test GI"}})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_gi_borrador("feat-x")
        assert result == {"contenido": {"titulo": "Test GI"}}

    async def test_returns_none_when_not_found(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_gi_borrador("feat-x")
        assert result is None

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("MCP fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.leer_gi_borrador("feat-x")

    async def test_uses_gi_borrador_tipo(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.leer_gi_borrador("feat-x")
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["tipo"] == "GI_BORRADOR"


class TestUpsertGiFinal:
    async def test_returns_artefacto_dict(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "art-1", "tipo": "GI_FINAL"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.upsert_gi_final("feat-x", {"version": "FINAL"})
        assert result["id"] == "art-1"

    async def test_passes_gi_final_tipo(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "art-1"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.upsert_gi_final("feat-x", {"key": "val"})
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["tipo"] == "GI_FINAL"
        assert args["grafo_id"] == "GRAFO_2"

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.upsert_gi_final("feat-x", {})


class TestLeerGiFinal:
    async def test_returns_dict(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "art-2", "tipo": "GI_FINAL"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_gi_final("feat-x")
        assert result["id"] == "art-2"

    async def test_returns_none_when_not_found(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_gi_final("feat-x")
        assert result is None

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.leer_gi_final("feat-x")
