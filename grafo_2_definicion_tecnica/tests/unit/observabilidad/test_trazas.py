"""Tests for grafo_2.observabilidad.trazas — configure_tracing and get_tracer."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

import grafo_2.observabilidad.trazas as trazas_mod


def _reset_module_globals() -> None:
    """Resetea los globales del módulo para tests aislados."""
    trazas_mod._tracer = None
    trazas_mod._provider = None


def test_configure_tracing_without_endpoint() -> None:
    """Sin endpoint OTLP no se configura BatchSpanProcessor."""
    _reset_module_globals()
    with patch("grafo_2.observabilidad.trazas.TracerProvider") as MockProvider, \
         patch("opentelemetry.trace.set_tracer_provider") as mock_set, \
         patch("opentelemetry.trace.get_tracer") as mock_get_tracer:
        mock_provider_instance = MagicMock()
        MockProvider.return_value = mock_provider_instance
        mock_get_tracer.return_value = MagicMock()

        trazas_mod.configure_tracing(otlp_endpoint="")

        MockProvider.assert_called_once()
        mock_set.assert_called_once_with(mock_provider_instance)
        mock_provider_instance.add_span_processor.assert_not_called()


def test_configure_tracing_with_endpoint() -> None:
    """Con endpoint OTLP se agrega BatchSpanProcessor al provider."""
    _reset_module_globals()
    mock_exporter = MagicMock()
    mock_processor = MagicMock()

    with patch("grafo_2.observabilidad.trazas.TracerProvider") as MockProvider, \
         patch("opentelemetry.trace.set_tracer_provider"), \
         patch("opentelemetry.trace.get_tracer"), \
         patch("grafo_2.observabilidad.trazas.BatchSpanProcessor", return_value=mock_processor), \
         patch.dict("sys.modules", {
             "opentelemetry.exporter.otlp.proto.grpc.trace_exporter": MagicMock(
                 OTLPSpanExporter=MagicMock(return_value=mock_exporter)
             )
         }):
        mock_provider_instance = MagicMock()
        MockProvider.return_value = mock_provider_instance

        trazas_mod.configure_tracing(otlp_endpoint="http://otlp:4317")

        mock_provider_instance.add_span_processor.assert_called_once_with(mock_processor)


def test_configure_tracing_otlp_import_error_is_swallowed() -> None:
    """Si el exporter OTLP no está disponible, configure_tracing no lanza."""
    _reset_module_globals()
    with patch("grafo_2.observabilidad.trazas.TracerProvider") as MockProvider, \
         patch("opentelemetry.trace.set_tracer_provider"), \
         patch("opentelemetry.trace.get_tracer"):
        mock_provider_instance = MagicMock()
        MockProvider.return_value = mock_provider_instance

        # Forzar ImportError al intentar importar OTLPSpanExporter
        original_import = __builtins__.__import__ if hasattr(__builtins__, "__import__") else __import__

        import builtins
        original = builtins.__import__

        def mock_import(name: str, *args, **kwargs):  # type: ignore[no-untyped-def]
            if "otlp" in name:
                raise ImportError("OTLP no disponible")
            return original(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=mock_import):
            # No debe lanzar
            trazas_mod.configure_tracing(otlp_endpoint="http://otlp:4317")


def test_get_tracer_returns_tracer() -> None:
    """get_tracer() retorna un objeto Tracer."""
    _reset_module_globals()
    fake_tracer = MagicMock()
    with patch("opentelemetry.trace.get_tracer", return_value=fake_tracer):
        tracer = trazas_mod.get_tracer()
    assert tracer is fake_tracer


def test_get_tracer_after_configure_tracing() -> None:
    """get_tracer() retorna el tracer configurado previamente."""
    _reset_module_globals()
    fake_tracer = MagicMock()
    with patch("grafo_2.observabilidad.trazas.TracerProvider"), \
         patch("opentelemetry.trace.set_tracer_provider"), \
         patch("opentelemetry.trace.get_tracer", return_value=fake_tracer):
        trazas_mod.configure_tracing("")
        result = trazas_mod.get_tracer()
    assert result is fake_tracer


def test_get_tracer_lazy_init_when_not_configured() -> None:
    """get_tracer() inicializa _tracer si es None."""
    _reset_module_globals()
    fake_tracer = MagicMock()
    with patch("opentelemetry.trace.get_tracer", return_value=fake_tracer):
        result = trazas_mod.get_tracer()
    assert result is fake_tracer
    assert trazas_mod._tracer is fake_tracer
