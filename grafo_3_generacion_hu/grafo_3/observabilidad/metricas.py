"""Observabilidad — métricas Prometheus para Grafo 3."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# Duración total del grafo (segundos)
grafo_duracion_segundos = Histogram(
    "grafo_3_duracion_segundos",
    "Duración total de ejecución del Grafo 3",
    ["grafo", "resultado"],
    buckets=[30, 60, 120, 300, 600, 1200, 3600],
)

# Rondas de generación de HUs ejecutadas
generacion_rondas_total = Counter(
    "grafo_3_rondas_total",
    "Total de rondas de generación de HUs ejecutadas",
    ["grafo"],
)

# Workers ejecutados por ronda
generacion_workers_ejecutados_total = Counter(
    "grafo_3_workers_ejecutados_total",
    "Total de workers de HU ejecutados",
    ["grafo", "worker"],
)

# HUs generadas por ronda
hus_generadas_total = Counter(
    "grafo_3_hus_generadas_total",
    "Total de Historias de Usuario generadas",
    ["grafo"],
)

# Items abiertos por ronda (Sub Crítico)
subcritico_items_abiertos = Histogram(
    "grafo_3_subcritico_items_abiertos",
    "Items abiertos detectados por el Sub Crítico por ronda",
    ["grafo"],
    buckets=[0, 1, 2, 3, 5, 8, 13, 21],
)

# Conexiones WebSocket activas
ws_conexiones_activas = Gauge(
    "grafo_3_ws_conexiones_activas",
    "Conexiones WebSocket activas",
    ["grafo"],
)
