"""Observabilidad — trazas distribuidas (OpenTelemetry) para Grafo 2."""
from __future__ import annotations

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


_tracer: trace.Tracer | None = None
_provider: TracerProvider | None = None


def configure_tracing(otlp_endpoint: str = "") -> None:
    global _tracer, _provider

    _provider = TracerProvider()

    if otlp_endpoint:
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
            _provider.add_span_processor(BatchSpanProcessor(exporter))
        except Exception:
            pass  # OTLP opcional — no bloquea el arranque

    trace.set_tracer_provider(_provider)
    _tracer = trace.get_tracer("grafo_2_definicion_tecnica")


def get_tracer() -> trace.Tracer:
    global _tracer
    if _tracer is None:
        _tracer = trace.get_tracer("grafo_2_definicion_tecnica")
    return _tracer
