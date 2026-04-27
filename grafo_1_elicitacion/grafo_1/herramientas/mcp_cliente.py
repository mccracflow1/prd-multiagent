"""MCPClient — cliente singleton para el MCP Server via langchain-mcp-adapters.

Conecta via Streamable HTTP transport y expone tools: Contexto, ADR, Sesión, GI, InterruptHITL.
El MCP Server (FastMCP v2) expone el endpoint en /mcp con streamable-http transport.

API de langchain-mcp-adapters >= 0.1.0:
  - MultiServerMCPClient NO tiene call_tool ni es context manager.
  - La forma correcta es: async with client.session("nombre") as session: session.call_tool(...)
  - session.call_tool(name, arguments) → CallToolResult
  - CallToolResult.content es list[TextContent | ...]; TextContent.text contiene el JSON.
"""
from __future__ import annotations

import json
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

_SERVER_NAME = "botsquad-mcp"


class MCPClient:
    """Cliente singleton para el MCP Server."""

    _instance: MCPClient | None = None
    _client: Any = None  # MultiServerMCPClient | None

    def __new__(cls) -> MCPClient:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self, mcp_server_url: str) -> None:
        """Registra la configuración de conexión con el MCP Server.

        No abre ninguna conexión TCP — MultiServerMCPClient solo almacena el config.
        La conexión real se abre por demanda en cada llamada a call_tool() via session().
        """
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
        """Llama a una herramienta MCP por nombre con los argumentos dados.

        Returns:
            list | dict | str según lo que retorne el MCP tool.
            None si el resultado no tiene contenido.

        Raises:
            RuntimeError: Si el cliente no está inicializado o el MCP retorna error.
        """
        import time

        from grafo_1.observabilidad.trazas import get_tracer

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
                    error_detail = str(result.content)
                    raise RuntimeError(
                        f"MCP tool '{tool_name}' retornó isError=True: {error_detail}"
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
                duration_ms = (time.monotonic() - start) * 1000
                span.set_attribute("mcp.duration_ms", duration_ms)
                span.record_exception(exc)
                raise


# Singleton global
mcp_client = MCPClient()
