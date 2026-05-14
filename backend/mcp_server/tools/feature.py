"""Tool Feature — lectura de contexto de feature para grafos.

Herramientas:
  feature_leer                — lee el estado y metadata de una feature
  feature_listar_por_proyecto — lista todas las features de un proyecto (solo lectura)

Los grafos usan estas herramientas para conocer el estado actual de la feature
en la que operan y para obtener contexto del backlog existente del proyecto.

Respuesta feature_leer: FeatureRead
  { id, proyecto_id, lt_responsable_id, titulo_idea, descripcion_idea,
    estado_flujo_feature, gi_artefacto_id, creado_en, actualizado_en }

Respuesta feature_listar_por_proyecto: list[FeatureResumen]
  [{ id, titulo_idea, descripcion_idea, estado_flujo_feature, feature_padre_id }]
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


@mcp.tool()
async def feature_listar_por_proyecto(
    proyecto_id: str,
    excluir_feature_id: str | None = None,
) -> list[dict]:
    """
    Lista todas las features de un proyecto para dar contexto del backlog existente.

    Grafo 0 usa esta herramienta al arrancar para detectar solapamiento o
    redundancia con features ya creadas antes de diagnosticar la idea actual.

    Parámetros:
      proyecto_id        — UUID del proyecto
      excluir_feature_id — UUID de la feature actual (se excluye del resultado)

    Respuesta: lista de FeatureResumen
      [{ id, titulo_idea, descripcion_idea, estado_flujo_feature, feature_padre_id }]
      Lista vacía si no hay otras features en el proyecto.
    """
    async with get_session() as db:
        features = await feature_service.listar_por_proyecto(
            db, proyecto_id=uuid.UUID(proyecto_id)
        )
        resultado = []
        for f in features:
            if excluir_feature_id and str(f.id) == excluir_feature_id:
                continue
            resultado.append(
                {
                    "id": str(f.id),
                    "titulo_idea": f.titulo_idea,
                    "descripcion_idea": f.descripcion_idea,
                    "estado_flujo_feature": (
                        f.estado_flujo_feature.value if f.estado_flujo_feature else None
                    ),
                    "feature_padre_id": (
                        str(f.feature_padre_id) if f.feature_padre_id else None
                    ),
                }
            )
        return resultado
