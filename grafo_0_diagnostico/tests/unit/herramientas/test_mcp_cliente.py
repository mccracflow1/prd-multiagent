"""Unit tests for grafo_0.herramientas.mcp_cliente."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Singleton behaviour
# ---------------------------------------------------------------------------

def test_mcp_client_is_singleton():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    a = MCPClient()
    b = MCPClient()
    assert a is b


# ---------------------------------------------------------------------------
# initialize
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_initialize_creates_multi_server_client():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    client._client = None  # reset for test isolation

    mock_msc_cls = MagicMock()
    mock_msc_instance = MagicMock()
    mock_msc_cls.return_value = mock_msc_instance

    with patch.dict("sys.modules", {"langchain_mcp_adapters.client": MagicMock(MultiServerMCPClient=mock_msc_cls)}):
        await client.initialize("http://mcp-server:8080")

    mock_msc_cls.assert_called_once()
    assert client._client is mock_msc_instance


@pytest.mark.asyncio
async def test_initialize_handles_import_error():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    client._client = None

    with patch("builtins.__import__", side_effect=ImportError("no module")):
        # The method catches ImportError internally via try/except inside
        # We patch the actual import path used by the method
        pass

    # Simulate ImportError path: patch langchain_mcp_adapters import
    import sys
    original = sys.modules.get("langchain_mcp_adapters.client")
    sys.modules["langchain_mcp_adapters.client"] = None  # type: ignore[assignment]
    try:
        await client.initialize("http://mcp-server:8080")
        # _client should remain None after ImportError
    finally:
        if original is None:
            sys.modules.pop("langchain_mcp_adapters.client", None)
        else:
            sys.modules["langchain_mcp_adapters.client"] = original


# ---------------------------------------------------------------------------
# get_tools
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_tools_returns_empty_when_client_none():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    client._client = None

    result = await client.get_tools()
    assert result == []


@pytest.mark.asyncio
async def test_get_tools_returns_list():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_inner = MagicMock()
    mock_inner.get_tools = AsyncMock(return_value=["tool_a", "tool_b"])
    client._client = mock_inner

    result = await client.get_tools()
    assert result == ["tool_a", "tool_b"]


@pytest.mark.asyncio
async def test_get_tools_returns_empty_on_exception():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_inner = MagicMock()
    mock_inner.get_tools = AsyncMock(side_effect=RuntimeError("connection failed"))
    client._client = mock_inner

    result = await client.get_tools()
    assert result == []


# ---------------------------------------------------------------------------
# call_tool
# ---------------------------------------------------------------------------

def _make_text_content(text: str) -> MagicMock:
    content = MagicMock()
    content.text = text
    return content


def _make_call_result(text: str, is_error: bool = False) -> MagicMock:
    result = MagicMock()
    result.isError = is_error
    result.content = [_make_text_content(text)]
    return result


@pytest.mark.asyncio
async def test_call_tool_raises_when_client_not_initialized():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    client._client = None

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer),
        patch("grafo_0.observabilidad.metricas.mcp_tool_latencia_ms"),
        pytest.raises(RuntimeError, match="no inicializado"),
    ):
        await client.call_tool("some_tool", {})


@pytest.mark.asyncio
async def test_call_tool_parses_json_response():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()

    payload = {"id": "123", "value": 42}
    mock_result = _make_call_result(json.dumps(payload))

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)

    mock_inner = MagicMock()
    mock_inner.session = MagicMock(return_value=mock_cm)
    client._client = mock_inner

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer),
        patch("grafo_0.observabilidad.metricas.mcp_tool_latencia_ms") as mock_hist,
    ):
        mock_hist.labels.return_value = MagicMock()
        result = await client.call_tool("my_tool", {"arg": "val"})

    assert result == payload


@pytest.mark.asyncio
async def test_call_tool_returns_raw_text_on_json_error():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_result = _make_call_result("not-json-at-all")

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)
    mock_inner = MagicMock()
    mock_inner.session = MagicMock(return_value=mock_cm)
    client._client = mock_inner

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer),
        patch("grafo_0.observabilidad.metricas.mcp_tool_latencia_ms") as mock_hist,
    ):
        mock_hist.labels.return_value = MagicMock()
        result = await client.call_tool("my_tool", {})

    assert result == "not-json-at-all"


@pytest.mark.asyncio
async def test_call_tool_raises_on_is_error():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_result = _make_call_result("error detail", is_error=True)

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)
    mock_inner = MagicMock()
    mock_inner.session = MagicMock(return_value=mock_cm)
    client._client = mock_inner

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer),
        patch("grafo_0.observabilidad.metricas.mcp_tool_latencia_ms") as mock_hist,
        pytest.raises(RuntimeError, match="isError=True"),
    ):
        mock_hist.labels.return_value = MagicMock()
        await client.call_tool("bad_tool", {})


@pytest.mark.asyncio
async def test_call_tool_returns_none_for_empty_content():
    from grafo_0.herramientas.mcp_cliente import MCPClient

    client = MCPClient()
    mock_result = MagicMock()
    mock_result.isError = False
    mock_result.content = []

    mock_session = AsyncMock()
    mock_session.call_tool = AsyncMock(return_value=mock_result)
    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)
    mock_inner = MagicMock()
    mock_inner.session = MagicMock(return_value=mock_cm)
    client._client = mock_inner

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with (
        patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer),
        patch("grafo_0.observabilidad.metricas.mcp_tool_latencia_ms") as mock_hist,
    ):
        mock_hist.labels.return_value = MagicMock()
        result = await client.call_tool("empty_tool", {})

    assert result is None
