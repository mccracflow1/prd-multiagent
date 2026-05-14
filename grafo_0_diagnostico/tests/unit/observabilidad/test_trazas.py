"""Tests for grafo_0.observabilidad.trazas."""
from __future__ import annotations

import pytest
from opentelemetry import trace

from grafo_0.observabilidad.trazas import configure_tracing, get_tracer


def test_get_tracer_returns_tracer():
    tracer = get_tracer()
    assert tracer is not None


def test_get_tracer_custom_name():
    tracer = get_tracer("test.module")
    assert tracer is not None


def test_configure_tracing_no_endpoint():
    """configure_tracing with empty endpoint should not raise."""
    configure_tracing(otlp_endpoint="")


def test_configure_tracing_sets_provider():
    configure_tracing(service_name="test-service", otlp_endpoint="")
    provider = trace.get_tracer_provider()
    assert provider is not None


def test_tracer_span_creation():
    """Tracer can create spans without errors (noop mode)."""
    configure_tracing(otlp_endpoint="")
    tracer = get_tracer()
    with tracer.start_as_current_span("test.span") as span:
        span.set_attribute("test.attr", "value")
        assert span is not None
