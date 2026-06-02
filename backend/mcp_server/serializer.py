"""Serialización de objetos SQLAlchemy → dict JSON-serializable.

La función _ser() convierte cualquier objeto del ORM a un dict plano que
puede ser serializado a JSON por FastMCP. Maneja correctamente:
  - UUID         → str
  - datetime     → ISO 8601 string
  - Enum         → .value  (str)
  - list / dict  → recursión elemento por elemento
  - ORM objects  → dict de sus atributos (excluye privados de SQLAlchemy)
  - None y primitivos (str, int, float, bool) → sin cambios
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any

_logger = logging.getLogger(__name__)

# Prefijo que SQLAlchemy usa para atributos internos del estado del ORM
_ORM_PRIVATE_PREFIX = "_"


def _ser(obj: Any) -> Any:
    """Convierte objetos SQLAlchemy/Python a dict completamente serializable.

    Aplica conversiones recursivas para tipos comunes de manera que el
    resultado pueda ser serializado a JSON sin errores de tipo.

    Args:
        obj: Cualquier objeto Python, incluyendo instancias del ORM.

    Returns:
        Un valor JSON-serializable equivalente al objeto recibido.
    """
    if obj is None:
        return None

    if isinstance(obj, list):
        return [_ser(item) for item in obj]

    if isinstance(obj, dict):
        return {k: _ser(v) for k, v in obj.items()}

    if isinstance(obj, uuid.UUID):
        return str(obj)

    if isinstance(obj, datetime):
        return obj.isoformat()

    if isinstance(obj, Enum):
        return obj.value

    if hasattr(obj, "__dict__"):
        result: dict[str, Any] = {}
        for k, v in vars(obj).items():
            if k.startswith(_ORM_PRIVATE_PREFIX):
                continue
            try:
                result[k] = _ser(v)
            except Exception as exc:  # noqa: BLE001 — atributo inesperado, se registra y se omite
                _logger.warning(
                    "No pudo serializar atributo '%s' de %s: %s",
                    k,
                    type(obj).__name__,
                    exc,
                )
        return result

    return obj
