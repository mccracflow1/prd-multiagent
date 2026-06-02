"""Instancia única de FastMCP — importada por todos los módulos de tools.

Este módulo expone la instancia ``mcp`` que actúa como punto de registro
central para todas las herramientas MCP del servidor botsquad-studio.
"""
from __future__ import annotations

from fastmcp import FastMCP

# ─── Constantes de configuración ─────────────────────────────────────────────
_MCP_NAME = "botsquad-studio-mcp"
_MCP_INSTRUCTIONS = (
    "Canal de memoria agente para botsquad-studio. "
    "Todos los grafos LangGraph acceden a PostgreSQL EXCLUSIVAMENTE a través "
    "de estas herramientas. Cada herramienta valida ACL según el grafo emisor."
)

mcp: FastMCP = FastMCP(
    name=_MCP_NAME,
    instructions=_MCP_INSTRUCTIONS,
)
