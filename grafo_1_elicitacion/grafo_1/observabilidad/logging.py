"""Configuración de logging estructurado con structlog — Grafo 1 Elicitación."""
from __future__ import annotations

import logging
import os
import sys

import structlog


class _FlushingStreamHandler(logging.StreamHandler):
    """StreamHandler que hace flush después de cada emit para Docker/TTY sin buffer."""

    def emit(self, record: logging.LogRecord) -> None:
        super().emit(record)
        self.flush()


def configure_logging(log_level: str = "INFO", log_format: str = "console") -> None:
    """Configura structlog para emitir logs legibles o JSON.

    Args:
        log_level:  Nivel mínimo de log (DEBUG, INFO, WARNING, ERROR).
        log_format: "console" para output legible en terminal (default).
                    "json" para output JSON estructurado (producción/agregadores).
    """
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

    if fmt == "console":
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

    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("opentelemetry").setLevel(logging.WARNING)


def get_logger(name: str = "grafo_1") -> structlog.stdlib.BoundLogger:
    """Retorna un logger structlog con el nombre dado."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]
