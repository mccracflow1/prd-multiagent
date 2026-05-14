"""Tests for grafo_3.observabilidad.trazas."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch


def test_get_tracer_returns_tracer():
    """get_tracer() returns an OpenTelemetry Tracer."""
    from grafo_3.observabilidad.trazas import get_tracer

    tracer = get_tracer()
    assert tracer is not None


def test_get_tracer_caches_instance():
    """get_tracer() returns same instance on repeated calls."""
    from grafo_3.observabilidad import trazas

    # Reset cached tracer
    trazas._tracer = None
    t1 = trazas.get_tracer()
    t2 = trazas.get_tracer()
    assert t1 is t2


def test_configure_tracing_no_endpoint():
    """configure_tracing() with empty endpoint does not raise."""
    from grafo_3.observabilidad.trazas import configure_tracing

    configure_tracing(otlp_endpoint="")


def test_configure_tracing_with_endpoint():
    """configure_tracing() with endpoint attempts OTLP setup (may fail gracefully)."""
    from grafo_3.observabilidad.trazas import configure_tracing

    with patch("grafo_3.observabilidad.trazas.OTLPSpanExporter", side_effect=ImportError("no otlp"), create=True):
        # Should not raise even if OTLP setup fails
        configure_tracing(otlp_endpoint="http://otel:4317")


def test_configure_tracing_sets_provider():
    """configure_tracing() sets a TracerProvider."""
    from grafo_3.observabilidad import trazas
    from grafo_3.observabilidad.trazas import configure_tracing
    from opentelemetry.sdk.trace import TracerProvider

    configure_tracing(otlp_endpoint="")
    assert trazas._provider is not None
    assert isinstance(trazas._provider, TracerProvider)
