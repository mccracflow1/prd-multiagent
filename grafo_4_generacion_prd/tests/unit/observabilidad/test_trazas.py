"""Unit tests for grafo_4.observabilidad.trazas."""
from __future__ import annotations


class TestConfigureTracing:
    def test_no_endpoint(self):
        from grafo_4.observabilidad.trazas import configure_tracing
        configure_tracing("")

    def test_with_endpoint(self):
        from grafo_4.observabilidad.trazas import configure_tracing
        configure_tracing("http://localhost:4317")


class TestGetTracer:
    def test_returns_tracer(self):
        from grafo_4.observabilidad.trazas import get_tracer
        tracer = get_tracer()
        assert tracer is not None
