"""mcp_cliente.py — Cliente singleton para el MCP Server (Grafo 2)."""
from __future__ import annotations

import json
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

_SERVER_NAME = "botsquad-mcp"


class MCPClient:
    _instance: MCPClient | None = None
    _client: Any = None

    def __new__(cls) -> MCPClient:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self, mcp_server_url: str) -> None:
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient

            self._client = MultiServerMCPClient(
                {
                    _SERVER_NAME: {
                        "transport": "streamable_http",
                        "url": f"{mcp_server_url}/mcp",
                    }
                }
            )
            logger.info("mcp_cliente.inicializado", url=mcp_server_url)
        except ImportError:
            logger.warning("mcp_cliente.langchain_mcp_adapters_no_disponible")
            self._client = None

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        import time

        from grafo_2.observabilidad.trazas import get_tracer

        tracer = get_tracer()
        with tracer.start_as_current_span(f"mcp.{tool_name}") as span:
            span.set_attribute("mcp.tool", tool_name)
            start = time.monotonic()
            try:
                if self._client is None:
                    raise RuntimeError("MCP client no inicializado")

                async with self._client.session(_SERVER_NAME) as session:
                    result = await session.call_tool(tool_name, arguments=arguments)

                duration_ms = (time.monotonic() - start) * 1000
                span.set_attribute("mcp.duration_ms", duration_ms)

                if result.isError:
                    raise RuntimeError(
                        f"MCP tool '{tool_name}' retornó isError=True: {result.content}"
                    )

                if not result.content:
                    return None

                first = result.content[0]
                if hasattr(first, "text"):
                    try:
                        return json.loads(first.text)
                    except (json.JSONDecodeError, ValueError):
                        return first.text

                return result.content

            except Exception as exc:
                span.set_attribute("mcp.duration_ms", (time.monotonic() - start) * 1000)
                span.record_exception(exc)
                raise


mcp_client = MCPClient()
