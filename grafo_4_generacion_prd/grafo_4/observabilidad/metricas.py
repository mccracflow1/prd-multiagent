"""Observabilidad — métricas Prometheus para Grafo 4."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# Duración total del grafo (segundos)
grafo_duracion_segundos = Histogram(
    "grafo_4_duracion_segundos",
    "Duración total de ejecución del Grafo 4",
    ["grafo", "resultado"],
    buckets=[30, 60, 120, 300, 600, 1200, 3600],
)

# Rondas de generación de PRD ejecutadas
generacion_rondas_total = Counter(
    "grafo_4_rondas_total",
    "Total de rondas de generación de PRD ejecutadas",
    ["grafo"],
)

# Workers ejecutados por ronda
generacion_workers_ejecutados_total = Counter(
    "grafo_4_workers_ejecutados_total",
    "Total de workers de PRD ejecutados",
    ["grafo", "worker"],
)

# Conflictos detectados por Sub Consistencia
conflictos_detectados_total = Counter(
    "grafo_4_conflictos_detectados_total",
    "Total de conflictos detectados por Sub Consistencia",
    ["grafo"],
)

# Items abiertos por ronda (Sub Crítico)
subcritico_items_abiertos = Histogram(
    "grafo_4_subcritico_items_abiertos",
    "Items abiertos detectados por el Sub Crítico por ronda",
    ["grafo"],
    buckets=[0, 1, 2, 3, 5, 8, 13, 21],
)

# Conexiones WebSocket activas
ws_conexiones_activas = Gauge(
    "grafo_4_ws_conexiones_activas",
    "Conexiones WebSocket activas",
    ["grafo"],
)
