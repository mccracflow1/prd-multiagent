"""Unit tests for grafo_4.observabilidad.metricas."""
from __future__ import annotations


class TestMetricas:
    def test_grafo_duracion_segundos_exists(self):
        from grafo_4.observabilidad.metricas import grafo_duracion_segundos
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="test").observe(1.0)

    def test_generacion_rondas_total_exists(self):
        from grafo_4.observabilidad.metricas import generacion_rondas_total
        generacion_rondas_total.labels(grafo="grafo_4").inc()

    def test_generacion_workers_ejecutados_total_exists(self):
        from grafo_4.observabilidad.metricas import generacion_workers_ejecutados_total
        generacion_workers_ejecutados_total.labels(grafo="grafo_4", worker="W1").inc()

    def test_conflictos_detectados_total_exists(self):
        from grafo_4.observabilidad.metricas import conflictos_detectados_total
        conflictos_detectados_total.labels(grafo="grafo_4").inc(0)

    def test_subcritico_items_abiertos_exists(self):
        from grafo_4.observabilidad.metricas import subcritico_items_abiertos
        subcritico_items_abiertos.labels(grafo="grafo_4").observe(0)

    def test_ws_conexiones_activas_exists(self):
        from grafo_4.observabilidad.metricas import ws_conexiones_activas
        ws_conexiones_activas.labels(grafo="grafo_4").inc(0)
