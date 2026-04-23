"""Configuración de logging estructurado con structlog.

Soporta dos modos controlados por la variable de entorno LOG_FORMAT:
  - "console"  (default)  → salida legible en terminal: timestamp [level] evento  campo=valor
  - "json"                → JSON compacto para agregadores (Loki, Datadog, etc.)

El FlushingStreamHandler garantiza que cada línea se escribe a stdout
inmediatamente, sin esperar a que el buffer de 4 KB se llene. Combinado
con PYTHONUNBUFFERED=1 en el entorno, los logs aparecen en `podman compose
logs -f` en tiempo real, nodo a nodo.
"""
from __future__ import annotations

import logging
import os
import sys

import structlog


class _FlushingStreamHandler(logging.StreamHandler):
    """StreamHandler que hace flush después de cada emit.

    Sin esto, Python en Docker (sin TTY) usa un buffer fully-buffered de 4 KB
    en stdout.  Los logs se acumularían en memoria y solo aparecerían cuando
    el buffer se llena o el proceso termina, haciendo `logs -f` inútil.
    """

    def emit(self, record: logging.LogRecord) -> None:
        super().emit(record)
        self.flush()


def configure_logging(log_level: str = "INFO", log_format: str = "console") -> None:
    """Configura structlog para emitir logs legibles o JSON.

    Args:
        log_level:  Nivel mínimo de log (DEBUG, INFO, WARNING, ERROR).
        log_format: "console" para output legible en terminal.
                    "json" para output JSON estructurado (producción/agregadores).
                    Si no se pasa, se lee de la env var LOG_FORMAT (default "console").
    """
    # La env var sobreescribe el argumento — permite override sin recompilar
    fmt = os.environ.get("LOG_FORMAT", log_format).lower()

    level = getattr(logging, log_level.upper(), logging.INFO)

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Renderer final según formato
    if fmt == "console":
        # ConsoleRenderer con colors=False: sin códigos ANSI (Docker no tiene TTY).
        # Formato: 2026-04-23T15:48:35Z [info     ] evento   campo=valor [logger]
        final_renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer(
            colors=False,
            sort_keys=True,
        )
    else:
        final_renderer = structlog.processors.JSONRenderer()

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            final_renderer,
        ],
    )

    handler = _FlushingStreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(level)

    # uvicorn.access en INFO para ver cada request HTTP en tiempo real
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    # Silenciar loggers ruidosos que no aportan contexto de negocio
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("opentelemetry").setLevel(logging.WARNING)


def get_logger(name: str = "grafo_0") -> structlog.stdlib.BoundLogger:
    """Retorna un logger structlog con el nombre dado."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]
