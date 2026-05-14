"""Tests for grafo_0.observabilidad.metricas — Prometheus metric objects."""
from __future__ import annotations

import pytest

from grafo_0.observabilidad.metricas import (
    grafo_duracion_segundos,
    grafo_tokens_total,
    hitl_tiempo_respuesta_humano_segundos,
    llm_reintentos_total,
    mcp_tool_latencia_ms,
    ws_conexiones_activas,
)


def test_grafo_duracion_segundos_is_histogram():
    from prometheus_client import Histogram
    assert isinstance(grafo_duracion_segundos, Histogram)


def test_grafo_tokens_total_is_counter():
    from prometheus_client import Counter
    assert isinstance(grafo_tokens_total, Counter)


def test_ws_conexiones_activas_is_gauge():
    from prometheus_client import Gauge
    assert isinstance(ws_conexiones_activas, Gauge)


def test_mcp_tool_latencia_ms_is_histogram():
    from prometheus_client import Histogram
    assert isinstance(mcp_tool_latencia_ms, Histogram)


def test_llm_reintentos_total_is_counter():
    from prometheus_client import Counter
    assert isinstance(llm_reintentos_total, Counter)


def test_hitl_tiempo_is_histogram():
    from prometheus_client import Histogram
    assert isinstance(hitl_tiempo_respuesta_humano_segundos, Histogram)


def test_metrics_can_be_recorded():
    """Smoke test: recording metrics does not raise."""
    grafo_tokens_total.labels(grafo="grafo_0", nodo="test").inc(1)
    mcp_tool_latencia_ms.labels(tool="test_tool").observe(42.0)
    ws_conexiones_activas.labels(grafo="grafo_0").inc()
    ws_conexiones_activas.labels(grafo="grafo_0").dec()
