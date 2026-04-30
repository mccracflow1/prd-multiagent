"""Observabilidad — métricas Prometheus para Grafo 2."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# Duración total del grafo (segundos)
grafo_duracion_segundos = Histogram(
    "grafo_2_duracion_segundos",
    "Duración total de ejecución del Grafo 2",
    ["grafo", "resultado"],
    buckets=[30, 60, 120, 300, 600, 1200, 3600],
)

# Rondas de definición técnica ejecutadas
definicion_rondas_total = Counter(
    "grafo_2_rondas_total",
    "Total de rondas de definición técnica ejecutadas",
    ["grafo"],
)

# Workers ejecutados por ronda
definicion_workers_ejecutados_total = Counter(
    "grafo_2_workers_ejecutados_total",
    "Total de workers ejecutados",
    ["grafo", "worker"],
)

# Items abiertos por ronda (Sub Crítico)
subcritico_items_abiertos = Histogram(
    "grafo_2_subcritico_items_abiertos",
    "Items abiertos detectados por el Sub Crítico por ronda",
    ["grafo"],
    buckets=[0, 1, 2, 3, 5, 8, 13, 21],
)

# Conexiones WebSocket activas
ws_conexiones_activas = Gauge(
    "grafo_2_ws_conexiones_activas",
    "Conexiones WebSocket activas",
    ["grafo"],
)

# ADRs escritos
adrs_escritos_total = Counter(
    "grafo_2_adrs_escritos_total",
    "Total de ADRs escritos en MCP",
    ["grafo", "tipo_adr"],
)
