"""Unit tests for grafo_1.observabilidad.trazas."""
from __future__ import annotations

import pytest
from opentelemetry import trace


def test_configure_tracing_no_endpoint():
    from grafo_1.observabilidad.trazas import configure_tracing
    # Should not raise; no-op when endpoint empty
    configure_tracing(otlp_endpoint="")


def test_configure_tracing_with_endpoint_import_error(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def mock_import(name, *args, **kwargs):
        if "otlp" in name.lower():
            raise ImportError("not available")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", mock_import)
    from grafo_1.observabilidad.trazas import configure_tracing
    configure_tracing(otlp_endpoint="http://localhost:4317")


def test_get_tracer_returns_tracer():
    from grafo_1.observabilidad.trazas import get_tracer
    tracer = get_tracer("test")
    assert tracer is not None
    assert hasattr(tracer, "start_as_current_span")
