"""Tests for grafo_2.observabilidad.metricas — Prometheus metric objects."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

from grafo_2.observabilidad import metricas


def test_grafo_duracion_segundos_is_histogram() -> None:
    assert isinstance(metricas.grafo_duracion_segundos, Histogram)


def test_definicion_rondas_total_is_counter() -> None:
    assert isinstance(metricas.definicion_rondas_total, Counter)


def test_definicion_workers_ejecutados_total_is_counter() -> None:
    assert isinstance(metricas.definicion_workers_ejecutados_total, Counter)


def test_subcritico_items_abiertos_is_histogram() -> None:
    assert isinstance(metricas.subcritico_items_abiertos, Histogram)


def test_ws_conexiones_activas_is_gauge() -> None:
    assert isinstance(metricas.ws_conexiones_activas, Gauge)


def test_adrs_escritos_total_is_counter() -> None:
    assert isinstance(metricas.adrs_escritos_total, Counter)


def test_grafo_duracion_labels_accessible() -> None:
    """Verificar que los labels del Histogram son accesibles."""
    labeled = metricas.grafo_duracion_segundos.labels(
        grafo="grafo_2", resultado="OK"
    )
    assert labeled is not None


def test_counter_increment_does_not_raise() -> None:
    """Los counters se pueden incrementar sin lanzar excepciones."""
    metricas.definicion_rondas_total.labels(grafo="grafo_2").inc()
    metricas.definicion_workers_ejecutados_total.labels(
        grafo="grafo_2", worker="SUB_ARQUITECTO"
    ).inc()
    metricas.adrs_escritos_total.labels(grafo="grafo_2", tipo_adr="FORMAL").inc()


def test_gauge_set_does_not_raise() -> None:
    """El Gauge se puede establecer sin lanzar excepciones."""
    metricas.ws_conexiones_activas.labels(grafo="grafo_2").set(5)
