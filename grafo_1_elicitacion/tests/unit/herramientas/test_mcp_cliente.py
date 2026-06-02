"""Unit tests for grafo_1.herramientas.mcp_cliente."""
from __future__ import annotations

import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch

from grafo_1.herramientas.mcp_cliente import MCPClient


@pytest.fixture
def fresh_client():
    """Return a new MCPClient instance (bypasses singleton for testing)."""
    client = object.__new__(MCPClient)
    client._client = None
    return client


@pytest.mark.asyncio
async def test_initialize_sets_client(fresh_client):
    mock_multi = MagicMock()
    with patch("grafo_1.herramientas.mcp_cliente.MCPClient.__new__", return_value=fresh_client):
        with patch("langchain_mcp_adapters.client.MultiServerMCPClient", return_value=mock_multi):
            await fresh_client.initialize("http://localhost:8001")
    assert fresh_client._client is mock_multi


@pytest.mark.asyncio
async def test_initialize_handles_import_error(fresh_client):
    with patch.dict("sys.modules", {"langchain_mcp_adapters.client": None}):
        # Patch the import inside initialize
        import builtins
        real = builtins.__import__

        def fail_import(name, *a, **k):
            if "langchain_mcp_adapters" in name:
                raise ImportError("not installed")
            return real(name, *a, **k)

        with patch.object(builtins, "__import__", fail_import):
            await fresh_client.initialize("http://localhost:8001")
    assert fresh_client._client is None


@pytest.mark.asyncio
async def test_call_tool_raises_when_not_initialized(fresh_client):
    fresh_client._client = None
    with pytest.raises(RuntimeError, match="no inicializado"):
        with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
            mt.return_value = MagicMock()
            mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
            await fresh_client.call_tool("some_tool", {})


@pytest.mark.asyncio
async def test_call_tool_returns_parsed_json(fresh_client):
    text_content = MagicMock()
    text_content.text = json.dumps({"id": "123", "data": "ok"})

    mock_result = MagicMock()
    mock_result.isError = False
    mock_result.content = [text_content]

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)

    mock_client = MagicMock()
    mock_client.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client.session.return_value.__aexit__ = AsyncMock(return_value=False)
    fresh_client._client = mock_client

    with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
        mt.return_value = MagicMock()
        mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
        result = await fresh_client.call_tool("my_tool", {"x": 1})

    assert result == {"id": "123", "data": "ok"}


@pytest.mark.asyncio
async def test_call_tool_returns_text_when_not_json(fresh_client):
    text_content = MagicMock()
    text_content.text = "not-json"

    mock_result = MagicMock()
    mock_result.isError = False
    mock_result.content = [text_content]

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_client = MagicMock()
    mock_client.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client.session.return_value.__aexit__ = AsyncMock(return_value=False)
    fresh_client._client = mock_client

    with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
        mt.return_value = MagicMock()
        mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
        result = await fresh_client.call_tool("my_tool", {})

    assert result == "not-json"


@pytest.mark.asyncio
async def test_call_tool_raises_on_is_error(fresh_client):
    mock_result = MagicMock()
    mock_result.isError = True
    mock_result.content = ["error detail"]

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_client = MagicMock()
    mock_client.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client.session.return_value.__aexit__ = AsyncMock(return_value=False)
    fresh_client._client = mock_client

    with pytest.raises(RuntimeError, match="isError=True"):
        with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
            mt.return_value = MagicMock()
            mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
            await fresh_client.call_tool("tool", {})


@pytest.mark.asyncio
async def test_call_tool_returns_none_when_no_content(fresh_client):
    mock_result = MagicMock()
    mock_result.isError = False
    mock_result.content = []

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_client = MagicMock()
    mock_client.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client.session.return_value.__aexit__ = AsyncMock(return_value=False)
    fresh_client._client = mock_client

    with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
        mt.return_value = MagicMock()
        mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
        result = await fresh_client.call_tool("tool", {})

    assert result is None


def test_singleton():
    from grafo_1.herramientas.mcp_cliente import mcp_client, MCPClient
    assert isinstance(mcp_client, MCPClient)
    # Singleton — same instance
    c2 = MCPClient()
    assert c2 is mcp_client
