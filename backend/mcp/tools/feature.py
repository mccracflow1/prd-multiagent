"""Tool Feature — lectura de contexto de feature para grafos.

Herramientas:
  feature_leer  — lee el estado y metadata de una feature

Los grafos usan esta herramienta para conocer el estado actual, el PO
responsable y el gi_artefacto_id de la feature en la que están operando.

Respuesta: FeatureRead
  { id, proyecto_id, lt_responsable_id, titulo_idea, descripcion_idea,
    estado_flujo_feature, gi_artefacto_id, creado_en, actualizado_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...services import feature_service
from ..instance import mcp
from ..serializer import _ser


@mcp.tool()
async def feature_leer(
    feature_id: str,
) -> dict | None:
    """
    Lee el estado completo de una feature.

    Todos los grafos (0-4) usan esta herramienta al arrancar para conocer
    el contexto de la feature: título, descripción, estado, LT responsable
    y el gi_artefacto_id si ya existe un GI aprobado.

    Respuesta: FeatureRead
      { id, proyecto_id, lt_responsable_id, titulo_idea, descripcion_idea,
        estado_flujo_feature, gi_artefacto_id, creado_en, actualizado_en }
      null si la feature no existe.
    """
    async with get_session() as db:
        feature = await feature_service.get(db, uuid.UUID(feature_id))
        return _ser(feature)
