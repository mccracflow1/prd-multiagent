"""Tests for grafo_2.herramientas.mcp_interrupt."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.herramientas.mcp_interrupt as mod


def _patch_tracer(mock_tracer: MagicMock):
    return patch("grafo_2.herramientas.mcp_interrupt.get_tracer", return_value=mock_tracer)


def _patch_mcp(mock_call: AsyncMock):
    return patch("grafo_2.herramientas.mcp_interrupt.mcp_client.call_tool", mock_call)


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


class TestCrearInterrupt:
    async def test_returns_interrupt_id(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "int-111"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.crear_interrupt("feat-x", "TANDA_PREGUNTAS", {"data": 1})
        assert result == "int-111"

    async def test_passes_correct_args(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "int-111"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.crear_interrupt("feat-abc", "GI_REVISION", {"key": "val"})
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["grafo_id"] == "GRAFO_2"
        assert args["feature_id"] == "feat-abc"
        assert args["tipo"] == "GI_REVISION"
        assert args["thread_id"] == "feat-abc"
        assert args["payload"] == {"key": "val"}

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("MCP down"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.crear_interrupt("feat-x", "TANDA_PREGUNTAS", {})


class TestLeerInterruptActivo:
    async def test_returns_dict_when_found(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "int-999", "tipo": "TANDA_PREGUNTAS"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_interrupt_activo("feat-x")
        assert result["id"] == "int-999"

    async def test_returns_none_when_no_interrupt(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_interrupt_activo("feat-x")
        assert result is None

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.leer_interrupt_activo("feat-x")


class TestMarcarProcesado:
    async def test_delegates_to_cliente_interno(self) -> None:
        mock_marcar = AsyncMock(return_value=True)
        # The lazy import inside marcar_procesado resolves at call time.
        # Patch at the source (cliente_interno) so the import sees the mock.
        with patch(
            "grafo_2.servicios.cliente_interno.marcar_interrupt_procesado",
            mock_marcar,
        ):
            result = await mod.marcar_procesado("int-123")
        assert result is True

    async def test_returns_false_when_delegate_returns_false(self) -> None:
        mock_marcar = AsyncMock(return_value=False)
        with patch(
            "grafo_2.servicios.cliente_interno.marcar_interrupt_procesado",
            mock_marcar,
        ):
            result = await mod.marcar_procesado("int-123")
        assert result is False
