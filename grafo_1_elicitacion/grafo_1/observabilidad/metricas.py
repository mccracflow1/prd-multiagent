"""Métricas Prometheus para grafo_1_elicitacion."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# --- Duración total del grafo ---
grafo_duracion_segundos = Histogram(
    "grafo1_duracion_segundos",
    "Duración total de ejecución del Grafo 1 en segundos",
    ["grafo", "resultado"],
    buckets=[1, 5, 10, 30, 60, 120, 300, 600, 1800],
)

# --- Tokens LLM consumidos por nodo ---
grafo_tokens_total = Counter(
    "grafo1_tokens_total",
    "Total de tokens LLM consumidos por el Grafo 1",
    ["grafo", "nodo"],
)

# --- Tiempo de respuesta humano en HITL (tanda de preguntas) ---
hitl_tiempo_respuesta_humano_segundos = Histogram(
    "grafo1_hitl_tiempo_respuesta_humano_segundos",
    "Tiempo que tarda el PO en responder una tanda de preguntas del Grafo 1",
    ["grafo"],
    buckets=[10, 30, 60, 120, 300, 600, 1800, 3600, 7200],
)

# --- Rondas de elicitación por sesión ---
elicitacion_rondas_total = Counter(
    "grafo1_elicitacion_rondas_total",
    "Total de rondas de elicitación ejecutadas",
    ["grafo"],
)

# --- Workers ejecutados por ronda ---
elicitacion_workers_ejecutados_total = Counter(
    "grafo1_elicitacion_workers_ejecutados_total",
    "Total de workers ejecutados en el loop de elicitación",
    ["grafo", "worker"],
)

# --- Conexiones WebSocket activas ---
ws_conexiones_activas = Gauge(
    "grafo1_ws_conexiones_activas",
    "Número de conexiones WebSocket activas por feature",
    ["grafo"],
)

# Alias legacy — por compatibilidad con código que aún use el nombre SSE
sse_conexiones_activas = ws_conexiones_activas

# --- Latencia de operaciones MCP ---
mcp_tool_latencia_ms = Histogram(
    "grafo1_mcp_tool_latencia_ms",
    "Latencia de llamadas a herramientas MCP del Grafo 1 en milisegundos",
    ["tool"],
    buckets=[10, 50, 100, 250, 500, 1000, 2500, 5000],
)

# --- Reintentos LLM ---
llm_reintentos_total = Counter(
    "grafo1_llm_reintentos_total",
    "Total de reintentos de llamadas LLM por nodo del Grafo 1",
    ["nodo"],
)

# --- Ítems abiertos detectados por Sub Crítico ---
subcritico_items_abiertos = Histogram(
    "grafo1_subcritico_items_abiertos",
    "Número de ítems abiertos detectados por Sub Crítico al final de cada ronda",
    ["grafo"],
    buckets=[0, 1, 2, 3, 5, 8, 13],
)
