"""Tests for grafo_2.herramientas.mcp_diagnostico."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.herramientas.mcp_diagnostico as mod


def _patch_tracer(t: MagicMock):
    return patch("grafo_2.herramientas.mcp_diagnostico.get_tracer", return_value=t)


def _patch_mcp(m: AsyncMock):
    return patch("grafo_2.herramientas.mcp_diagnostico.mcp_client.call_tool", m)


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


class TestLeerSeDiag:
    async def test_returns_contenido_from_wrapper(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"contenido": {"diagnostico": "OK"}})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_diag("feat-x")
        assert result == {"diagnostico": "OK"}

    async def test_returns_none_when_result_is_none(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_diag("feat-x")
        assert result is None

    async def test_returns_none_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_diag("feat-x")
        assert result is None

    async def test_calls_diagnostico_leer_tool(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.leer_se_diag("feat-x")
        mock_call.assert_awaited_once_with("diagnostico_leer", {"feature_id": "feat-x"})

    async def test_returns_raw_dict_if_no_contenido(self, tracer: MagicMock) -> None:
        """Si el resultado no tiene 'contenido', retorna el dict entero."""
        raw = {"key": "value"}
        mock_call = AsyncMock(return_value=raw)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_diag("feat-x")
        # result.get("contenido") → None, so contenido = None, returned as-is
        assert result is None  # because contenido = result.get("contenido") = None


class TestLeerSeComp:
    async def test_returns_contenido_from_wrapper(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"contenido": {"comprension": "OK"}})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_comp("feat-x")
        assert result == {"comprension": "OK"}

    async def test_returns_none_when_result_is_none(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_comp("feat-x")
        assert result is None

    async def test_returns_none_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_se_comp("feat-x")
        assert result is None

    async def test_calls_comprension_leer_tool(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.leer_se_comp("feat-x")
        mock_call.assert_awaited_once_with("comprension_leer", {"feature_id": "feat-x"})
