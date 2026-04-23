"""Instancia única de FastMCP — importada por todos los módulos de tools."""
from fastmcp import FastMCP

mcp = FastMCP(
    name="botsquad-studio-mcp",
    instructions=(
        "Canal de memoria agente para botsquad-studio. "
        "Todos los grafos LangGraph acceden a PostgreSQL EXCLUSIVAMENTE a través "
        "de estas herramientas. Cada herramienta valida ACL según el grafo emisor."
    ),
)
