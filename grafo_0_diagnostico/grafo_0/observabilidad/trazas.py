"""Configuración de trazas distribuidas con OpenTelemetry."""
from __future__ import annotations

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter


def configure_tracing(
    service_name: str = "grafo-0-diagnostico",
    otlp_endpoint: str = "",
) -> None:
    """
    Inicializa el OTel SDK.

    Si otlp_endpoint está vacío, opera en modo no-op (no exporta trazas).
    """
    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)

    if otlp_endpoint:
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
            provider.add_span_processor(BatchSpanProcessor(exporter))
        except ImportError:
            # Si el exporter OTLP no está instalado, fallback a consola en dev
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    # Sin endpoint → sin exportador → las trazas se crean pero se descartan

    trace.set_tracer_provider(provider)


def get_tracer(name: str = "grafo_0") -> trace.Tracer:
    """Retorna un tracer OTel con el nombre dado."""
    return trace.get_tracer(name)
