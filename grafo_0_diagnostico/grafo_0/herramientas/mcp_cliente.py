"""MCPClient — cliente singleton para el MCP Server via langchain-mcp-adapters.

Conecta via SSE transport y expone tools: Contexto, ADR, Sesión, InterruptHITL.
"""
from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class MCPClient:
    """Cliente singleton para el MCP Server."""

    _instance: MCPClient | None = None
    _tools: list[Any] | None = None
    _session: object | None = None
    _client: Any = None

    def __new__(cls) -> MCPClient:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self, mcp_server_url: str) -> None:
        """Inicializa la conexión con el MCP Server via SSE transport."""
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient

            self._mcp_url = mcp_server_url
            self._client = MultiServerMCPClient(
                {
                    "botsquad-mcp": {
                        "transport": "sse",
                        "url": f"{mcp_server_url}/sse",
                    }
                }
            )
            logger.info("mcp_cliente.inicializado", url=mcp_server_url)
        except ImportError:
            logger.warning("mcp_cliente.langchain_mcp_adapters_no_disponible")
            self._client = None

    async def get_tools(self) -> list[Any]:
        """Retorna la lista de tools disponibles en el MCP Server."""
        if self._client is None:
            return []
        try:
            tools = await self._client.get_tools()
            logger.info("mcp_cliente.tools_cargados", count=len(tools))
            return tools  # type: ignore[no-any-return]
        except Exception as exc:
            logger.error("mcp_cliente.error_cargando_tools", error=str(exc))
            return []

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        """Llama a una herramienta MCP por nombre con los argumentos dados."""
        import time

        from grafo_0.observabilidad.metricas import mcp_tool_latencia_ms
        from grafo_0.observabilidad.trazas import get_tracer

        tracer = get_tracer()
        with tracer.start_as_current_span(f"mcp.{tool_name}") as span:
            span.set_attribute("mcp.tool", tool_name)
            start = time.monotonic()
            try:
                if self._client is None:
                    raise RuntimeError("MCP client no inicializado")

                result = await self._client.call_tool(tool_name, arguments)
                duration_ms = (time.monotonic() - start) * 1000
                span.set_attribute("mcp.duration_ms", duration_ms)
                mcp_tool_latencia_ms.labels(tool=tool_name).observe(duration_ms)
                return result
            except Exception as exc:
                duration_ms = (time.monotonic() - start) * 1000
                span.set_attribute("mcp.duration_ms", duration_ms)
                span.record_exception(exc)
                raise


# Singleton global
mcp_client = MCPClient()
