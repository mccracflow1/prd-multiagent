"""Unit tests for grafo_1.observabilidad.metricas."""
from __future__ import annotations

import pytest


def test_metrics_importable():
    from grafo_1.observabilidad.metricas import (
        elicitacion_rondas_total,
        elicitacion_workers_ejecutados_total,
        grafo_duracion_segundos,
        grafo_tokens_total,
        hitl_tiempo_respuesta_humano_segundos,
        llm_reintentos_total,
        mcp_tool_latencia_ms,
        sse_conexiones_activas,
        subcritico_items_abiertos,
        ws_conexiones_activas,
    )


def test_sse_alias_is_same_as_ws():
    from grafo_1.observabilidad.metricas import sse_conexiones_activas, ws_conexiones_activas
    assert sse_conexiones_activas is ws_conexiones_activas


def test_elicitacion_rondas_counter_incrementable():
    from grafo_1.observabilidad.metricas import elicitacion_rondas_total
    # Should not raise
    elicitacion_rondas_total.labels(grafo="grafo_1").inc()


def test_subcritico_histogram_observable():
    from grafo_1.observabilidad.metricas import subcritico_items_abiertos
    subcritico_items_abiertos.labels(grafo="grafo_1").observe(3)
