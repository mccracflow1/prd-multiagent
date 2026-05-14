"""Reusable logging filters for uvicorn access logs."""
from __future__ import annotations

import logging
import re

_UVICORN_ACCESS_LOGGER = "uvicorn.access"


class SuppressAccessNoise(logging.Filter):
    """Drop low-interest access-log records from uvicorn.

    Filtered patterns:
    - ``GET /health`` — docker-compose healthcheck (every ~10 s).
    """

    _SKIP: re.Pattern[str] = re.compile(r'"GET /health HTTP')

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        return not self._SKIP.search(record.getMessage())


def install_suppress_access_noise() -> None:
    """Attach :class:`SuppressAccessNoise` to the uvicorn access logger."""
    logging.getLogger(_UVICORN_ACCESS_LOGGER).addFilter(SuppressAccessNoise())