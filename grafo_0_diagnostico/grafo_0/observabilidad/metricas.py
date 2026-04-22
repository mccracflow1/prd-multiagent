"""Métricas Prometheus para grafo_0_diagnostico."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# --- Duración total del grafo ---
grafo_duracion_segundos = Histogram(
    "grafo_duracion_segundos",
    "Duración total de ejecución del grafo en segundos",
    ["grafo", "resultado"],
    buckets=[1, 5, 10, 15, 30, 60, 120, 300],
)

# --- Tokens LLM consumidos ---
grafo_tokens_total = Counter(
    "grafo_tokens_total",
    "Total de tokens LLM consumidos",
    ["grafo", "nodo"],
)

# --- Tiempo de respuesta humano en HITL ---
hitl_tiempo_respuesta_humano_segundos = Histogram(
    "hitl_tiempo_respuesta_humano_segundos",
    "Tiempo que tarda el PO en responder un interrupt HITL",
    ["grafo", "fase"],
    buckets=[10, 30, 60, 120, 300, 600, 1800, 3600],
)

# --- Conexiones WebSocket activas ---
ws_conexiones_activas = Gauge(
    "ws_conexiones_activas",
    "Número de conexiones WebSocket activas por feature",
    ["grafo"],
)

# --- Latencia de operaciones MCP ---
mcp_tool_latencia_ms = Histogram(
    "mcp_tool_latencia_ms",
    "Latencia de llamadas a herramientas MCP en milisegundos",
    ["tool"],
    buckets=[10, 50, 100, 250, 500, 1000, 2500, 5000],
)

# --- Reintentos LLM ---
llm_reintentos_total = Counter(
    "llm_reintentos_total",
    "Total de reintentos de llamadas LLM por nodo",
    ["nodo"],
)
