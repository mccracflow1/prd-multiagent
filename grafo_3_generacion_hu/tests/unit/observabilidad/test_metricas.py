"""Tests for grafo_3.observabilidad.metricas."""
from __future__ import annotations

import pytest


def test_metrics_exist():
    """All expected Prometheus metrics are defined."""
    from grafo_3.observabilidad import metricas

    assert hasattr(metricas, "grafo_duracion_segundos")
    assert hasattr(metricas, "generacion_rondas_total")
    assert hasattr(metricas, "generacion_workers_ejecutados_total")
    assert hasattr(metricas, "hus_generadas_total")
    assert hasattr(metricas, "subcritico_items_abiertos")
    assert hasattr(metricas, "ws_conexiones_activas")


def test_counter_labels():
    """generacion_rondas_total accepts 'grafo' label."""
    from grafo_3.observabilidad.metricas import generacion_rondas_total

    # Should not raise
    generacion_rondas_total.labels(grafo="test").inc(0)


def test_histogram_labels():
    """grafo_duracion_segundos accepts grafo and resultado labels."""
    from grafo_3.observabilidad.metricas import grafo_duracion_segundos

    grafo_duracion_segundos.labels(grafo="test", resultado="completado").observe(1.0)


def test_worker_counter_labels():
    """generacion_workers_ejecutados_total accepts grafo and worker labels."""
    from grafo_3.observabilidad.metricas import generacion_workers_ejecutados_total

    generacion_workers_ejecutados_total.labels(grafo="test", worker="sub_backend").inc(0)


def test_subcritico_histogram_labels():
    """subcritico_items_abiertos accepts grafo label."""
    from grafo_3.observabilidad.metricas import subcritico_items_abiertos

    subcritico_items_abiertos.labels(grafo="test").observe(0)


def test_ws_gauge_labels():
    """ws_conexiones_activas accepts grafo label."""
    from grafo_3.observabilidad.metricas import ws_conexiones_activas

    ws_conexiones_activas.labels(grafo="test").inc(0)
