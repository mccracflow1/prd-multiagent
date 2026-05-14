"""Tool GI — artefacto GI Borrador y GI Final.

Herramientas:
  gi_leer    — lee el GI más reciente (todos los grafos)
  gi_escribir — upsert con versionado (GRAFO_1 para GI_BORRADOR, GRAFO_2 para GI_FINAL)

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

# ─── Constantes ───────────────────────────────────────────────────────────────
_TIPO_GI_DEFAULT = "GI_FINAL"


@mcp.tool()
async def gi_leer(
    feature_id: str,
    tipo: str = _TIPO_GI_DEFAULT,
) -> dict | None:
    """
    Lee el GI más reciente (GI_BORRADOR o GI_FINAL) de una feature.

    tipo:
      GI_BORRADOR — usado por GRAFO_2 al inicio para leer el borrador de elicitación.
      GI_FINAL    — usado por GRAFO_3 y GRAFO_4 para leer la especificación técnica.

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
      null si no existe ningún artefacto de ese tipo.
    """
    async with get_session() as db:
        artefacto = await artefacto_service.get_ultimo_por_tipo(
            db,
            feature_id=uuid.UUID(feature_id),
            tipo=TipoArtefacto(tipo),
        )
        return _ser(artefacto)


@mcp.tool()
async def gi_escribir(
    grafo_id: str,
    feature_id: str,
    tipo: str,
    contenido: dict,
) -> dict:
    """
    Escribe o actualiza el artefacto GI de una feature (upsert con versionado).

    ACL:
      tipo=GI_BORRADOR — solo GRAFO_1 al cerrar la sesión de elicitación.
      tipo=GI_FINAL    — solo GRAFO_2 tras consolidación técnica.

    contenido: payload completo del GI. Para GI_FINAL debe incluir:
      { descripcionFuncional, componentesTecnicos, adrs, nfrs: [{ metrica, valor, unidad, tipo }] }

    Cada llamada incrementa la versión si ya existe un artefacto del mismo tipo.

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
    """
    tipo_artefacto = TipoArtefacto(tipo)
    check_acl_artefacto(grafo_id, tipo_artefacto)

    async with get_session() as db:
        artefacto = await artefacto_service.upsert(
            db,
            feature_id=uuid.UUID(feature_id),
            grafo_id=grafo_id,
            tipo_artefacto=tipo_artefacto,
            contenido=contenido,
        )
        return _ser(artefacto)
