"""Tool Contexto — memoria activa del grafo por sesión.

Herramientas:
  contexto_upsert — escribe/actualiza el contexto de ronda (todos los grafos)
  contexto_leer   — lee el contexto más reciente de un grafo (todos los grafos)

Respuesta: ArtefactoMemoriaRead
  { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...models.domain import TipoArtefacto
from ...services import artefacto_service
from ..acl import check_acl_artefacto
from ..instance import mcp
from ..serializer import _ser


@mcp.tool()
async def contexto_upsert(
    grafo_id: str,
    feature_id: str,
    contenido: dict,
) -> dict:
    """
    Upsert del contexto de sesión activa de un grafo.

    Todos los grafos (GRAFO_0 a GRAFO_4) pueden escribir CONTEXTO_SESION al final
    de cada ronda para preservar el estado entre invocaciones.

    contenido esperado:
      {
        grafo:           str,
        rondaActual:     int,
        estadoItems:     dict,
        ultimaSintesis:  str,
        historialRondas: list
      }

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
    """
    check_acl_artefacto(grafo_id, TipoArtefacto.CONTEXTO_SESION)
    async with get_session() as db:
        artefacto = await artefacto_service.upsert(
            db,
            feature_id=uuid.UUID(feature_id),
            grafo_id=grafo_id,
            tipo_artefacto=TipoArtefacto.CONTEXTO_SESION,
            contenido=contenido,
        )
        return _ser(artefacto)


@mcp.tool()
async def contexto_leer(
    feature_id: str,
    grafo_id: str,
) -> dict | None:
    """
    Lee el contexto de sesión más reciente de un grafo para una feature.

    Todos los grafos pueden leer su propio CONTEXTO_SESION.
    Retorna el artefacto con la versión más alta.

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
      null si no existe contexto para ese grafo y feature.
    """
    async with get_session() as db:
        artefactos = await artefacto_service.listar_por_feature(
            db, feature_id=uuid.UUID(feature_id)
        )
        contextos = [
            a for a in artefactos
            if a.tipo_artefacto == TipoArtefacto.CONTEXTO_SESION
            and a.grafo_id == grafo_id
        ]
        if not contextos:
            return None
        ultimo = max(contextos, key=lambda a: a.version)
        return _ser(ultimo)
