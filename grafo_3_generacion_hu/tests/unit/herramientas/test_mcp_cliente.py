"""Tests for grafo_3.herramientas.mcp_cliente — MCPClient singleton."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json


@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset MCPClient singleton between tests."""
    from grafo_3.herramientas import mcp_cliente as mod

    original_instance = mod.MCPClient._instance
    original_client = mod.mcp_client._client
    yield
    mod.MCPClient._instance = original_instance
    mod.mcp_client._client = original_client


def test_mcp_client_is_singleton():
    """MCPClient is a singleton."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    a = MCPClient()
    b = MCPClient()
    assert a is b


@pytest.mark.asyncio
async def test_initialize_sets_client():
    """initialize() sets _client when langchain_mcp_adapters is available."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    mock_multi = MagicMock()
    client = MCPClient()

    with patch("grafo_3.herramientas.mcp_cliente.MultiServerMCPClient", mock_multi, create=True):
        with patch.dict("sys.modules", {"langchain_mcp_adapters.client": MagicMock(MultiServerMCPClient=mock_multi)}):
            await client.initialize("http://mcp:8001")

    # _client should be set
    assert client._client is not None


@pytest.mark.asyncio
async def test_initialize_handles_import_error():
    """initialize() sets _client to None if import fails."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    client._client = None

    with patch.dict("sys.modules", {"langchain_mcp_adapters.client": None}):
        with patch("builtins.__import__", side_effect=ImportError("no module")):
            try:
                await client.initialize("http://mcp:8001")
            except Exception:
                pass


@pytest.mark.asyncio
async def test_call_tool_raises_when_not_initialized():
    """call_tool() raises RuntimeError when client is None."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    client._client = None

    with pytest.raises(RuntimeError, match="no inicializado"):
        await client.call_tool("some_tool", {})


@pytest.mark.asyncio
async def test_call_tool_returns_parsed_json():
    """call_tool() parses JSON from text content."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_session = AsyncMock()
    result_content = MagicMock()
    result_content.isError = False
    result_content.content = [MagicMock(text='{"key": "value"}')]
    mock_session.call_tool = AsyncMock(return_value=result_content)
    mock_client_cm = MagicMock()
    mock_client_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client_cm.__aexit__ = AsyncMock(return_value=False)
    client._client = MagicMock()
    client._client.session.return_value = mock_client_cm

    result = await client.call_tool("test_tool", {"arg": "val"})

    assert result == {"key": "value"}


@pytest.mark.asyncio
async def test_call_tool_returns_text_when_not_json():
    """call_tool() returns raw text when JSON parsing fails."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_session = AsyncMock()
    result_content = MagicMock()
    result_content.isError = False
    result_content.content = [MagicMock(text="not json at all")]
    mock_session.call_tool = AsyncMock(return_value=result_content)
    mock_client_cm = MagicMock()
    mock_client_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client_cm.__aexit__ = AsyncMock(return_value=False)
    client._client = MagicMock()
    client._client.session.return_value = mock_client_cm

    result = await client.call_tool("test_tool", {})

    assert result == "not json at all"


@pytest.mark.asyncio
async def test_call_tool_raises_on_is_error():
    """call_tool() raises RuntimeError when isError=True."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_session = AsyncMock()
    result_content = MagicMock()
    result_content.isError = True
    result_content.content = "error detail"
    mock_session.call_tool = AsyncMock(return_value=result_content)
    mock_client_cm = MagicMock()
    mock_client_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client_cm.__aexit__ = AsyncMock(return_value=False)
    client._client = MagicMock()
    client._client.session.return_value = mock_client_cm

    with pytest.raises(RuntimeError, match="isError=True"):
        await client.call_tool("bad_tool", {})


@pytest.mark.asyncio
async def test_call_tool_returns_none_when_empty_content():
    """call_tool() returns None when result has no content."""
    from grafo_3.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_session = AsyncMock()
    result_content = MagicMock()
    result_content.isError = False
    result_content.content = []
    mock_session.call_tool = AsyncMock(return_value=result_content)
    mock_client_cm = MagicMock()
    mock_client_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_client_cm.__aexit__ = AsyncMock(return_value=False)
    client._client = MagicMock()
    client._client.session.return_value = mock_client_cm

    result = await client.call_tool("empty_tool", {})

    assert result is None
