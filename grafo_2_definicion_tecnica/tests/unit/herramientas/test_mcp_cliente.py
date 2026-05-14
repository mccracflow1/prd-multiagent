"""Tests for grafo_2.herramientas.mcp_cliente — MCPClient singleton."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_2.herramientas.mcp_cliente import MCPClient, mcp_client


def _make_span() -> MagicMock:
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    return span


def _make_tracer(span: MagicMock) -> MagicMock:
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


def _make_mcp_internal(result_mock: MagicMock) -> MagicMock:
    """Crea mock del _client interno con .session() async context manager."""
    session = AsyncMock()
    session.call_tool = AsyncMock(return_value=result_mock)

    ctx_mgr = MagicMock()
    ctx_mgr.__aenter__ = AsyncMock(return_value=session)
    ctx_mgr.__aexit__ = AsyncMock(return_value=False)

    internal = MagicMock()
    internal.session.return_value = ctx_mgr
    return internal


class TestMCPClientSingleton:
    def test_singleton_pattern(self) -> None:
        MCPClient._instance = None
        c1 = MCPClient()
        c2 = MCPClient()
        assert c1 is c2

    def test_module_level_singleton(self) -> None:
        assert isinstance(mcp_client, MCPClient)


class TestMCPClientCallTool:
    """Tests que usan el módulo-level mcp_client con _client mocked in place."""

    async def test_call_tool_returns_parsed_json(self) -> None:
        content_item = MagicMock()
        content_item.text = json.dumps({"key": "value"})
        result_mock = MagicMock()
        result_mock.isError = False
        result_mock.content = [content_item]

        internal = _make_mcp_internal(result_mock)
        span = _make_span()
        tracer = _make_tracer(span)

        original_client = mcp_client._client
        try:
            mcp_client._client = internal
            with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
                result = await mcp_client.call_tool("my_tool", {"arg": 1})
        finally:
            mcp_client._client = original_client

        assert result == {"key": "value"}

    async def test_call_tool_returns_raw_text_if_not_json(self) -> None:
        content_item = MagicMock()
        content_item.text = "plain text"
        result_mock = MagicMock()
        result_mock.isError = False
        result_mock.content = [content_item]

        internal = _make_mcp_internal(result_mock)
        span = _make_span()
        tracer = _make_tracer(span)

        original_client = mcp_client._client
        try:
            mcp_client._client = internal
            with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
                result = await mcp_client.call_tool("my_tool", {})
        finally:
            mcp_client._client = original_client

        assert result == "plain text"

    async def test_call_tool_raises_if_client_not_initialized(self) -> None:
        span = _make_span()
        tracer = _make_tracer(span)

        original_client = mcp_client._client
        try:
            mcp_client._client = None
            with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
                with pytest.raises(RuntimeError, match="MCP client no inicializado"):
                    await mcp_client.call_tool("any_tool", {})
        finally:
            mcp_client._client = original_client

    async def test_call_tool_raises_if_is_error(self) -> None:
        result_mock = MagicMock()
        result_mock.isError = True
        result_mock.content = [MagicMock(text="error details")]

        internal = _make_mcp_internal(result_mock)
        span = _make_span()
        tracer = _make_tracer(span)

        original_client = mcp_client._client
        try:
            mcp_client._client = internal
            with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
                with pytest.raises(RuntimeError, match="isError=True"):
                    await mcp_client.call_tool("my_tool", {})
        finally:
            mcp_client._client = original_client

    async def test_call_tool_returns_none_if_empty_content(self) -> None:
        result_mock = MagicMock()
        result_mock.isError = False
        result_mock.content = []

        internal = _make_mcp_internal(result_mock)
        span = _make_span()
        tracer = _make_tracer(span)

        original_client = mcp_client._client
        try:
            mcp_client._client = internal
            with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
                result = await mcp_client.call_tool("my_tool", {})
        finally:
            mcp_client._client = original_client

        assert result is None

    async def test_call_tool_records_exception_on_span(self) -> None:
        span = _make_span()
        tracer = _make_tracer(span)

        original_client = mcp_client._client
        try:
            mcp_client._client = None  # Will raise RuntimeError
            with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
                with pytest.raises(RuntimeError):
                    await mcp_client.call_tool("tool", {})
        finally:
            mcp_client._client = original_client

        span.record_exception.assert_called_once()
