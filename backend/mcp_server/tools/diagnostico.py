"""Tool Diagnóstico — Grafo 0: SeDiag y SeComp.

Herramientas:
  diagnostico_escribir  — escribe el artefacto SE_DIAG (Fase 0 de Grafo 0)
  comprension_escribir  — escribe el artefacto SE_COMP (Fase 1 de Grafo 0)
  diagnostico_leer      — lee el SE_DIAG más reciente de una feature
  comprension_leer      — lee el SE_COMP más reciente de una feature

Solo GRAFO_0 puede usar estas herramientas (hardcoded, no necesita grafo_id).

Respuesta de todas las herramientas: ArtefactoMemoriaRead
  { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...models.domain import TipoArtefacto
from ...services import artefacto_service
from ..instance import mcp
from ..serializer import _ser

# ─── Constante: identificador fijo del grafo propietario de estas herramientas ─
_GRAFO_DIAGNOSTICO = "GRAFO_0"


@mcp.tool()
async def diagnostico_escribir(
    feature_id: str,
    contenido: dict,
) -> dict:
    """
    Grafo 0 — Orquestador escribe el artefacto de diagnóstico (SE_DIAG).

    Llamar al completar la Fase 0 y antes del primer HITL con el PO.

    contenido esperado (SeDiag):
      {
        vaciosDetectados:           [{ area: str, descripcion: str }],
        supuestosImplicitos:        [{ supuesto: str, riesgo: str }],
        contradiccionesDetectadas:  [{ descripcion: str, elementos: str }],
        evaluacionAlcance:          { tipo: "FEATURE"|"EPICO"|"TAREA", justificacion: str, recomendacion: str | null },
        conflictosADR:              [{ adr_referencia: str, tipo_conflicto: str, descripcion: str }],
        correccionesPO:             str | null
      }

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
    """
    async with get_session() as db:
        artefacto = await artefacto_service.upsert(
            db,
            feature_id=uuid.UUID(feature_id),
            grafo_id=_GRAFO_DIAGNOSTICO,
            tipo_artefacto=TipoArtefacto.SE_DIAG,
            contenido=contenido,
        )
        return _ser(artefacto)


@mcp.tool()
async def comprension_escribir(
    feature_id: str,
    contenido: dict,
) -> dict:
    """
    Grafo 0 — Orquestador escribe el artefacto de comprensión (SE_COMP).

    Llamar al completar la Fase 1 y antes del segundo HITL con el PO.
    Los cuatro campos requeridos deben ser no-vacíos (validación SC-010).

    contenido esperado (SeComp):
      {
        queSeVaAConstruir:     str  (requerido, min 20 chars),
        objetivoNegocio:       str  (requerido, min 20 chars),
        valorEntregado:        str  (requerido, min 10 chars),
        alcance:               str  (requerido, min 10 chars),
        fueraDeAlcance:        str | null,
        dependenciasConocidas: [{ nombre: str, tipo: "SISTEMA"|"MODULO"|"SERVICIO"|"EQUIPO", descripcion: str }],
        correccionesPO:        str | null
      }

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
    """
    async with get_session() as db:
        artefacto = await artefacto_service.upsert(
            db,
            feature_id=uuid.UUID(feature_id),
            grafo_id=_GRAFO_DIAGNOSTICO,
            tipo_artefacto=TipoArtefacto.SE_COMP,
            contenido=contenido,
        )
        return _ser(artefacto)


@mcp.tool()
async def diagnostico_leer(
    feature_id: str,
) -> dict | None:
    """
    Lee el artefacto de diagnóstico (SE_DIAG) más reciente de una feature.

    Usado por Grafo 1 al arrancar para cargar el contexto de diagnóstico
    generado por Grafo 0. También útil para que el Orquestador de Grafo 0
    verifique la versión actual antes de sobreescribir.

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
      null si no existe aún.
    """
    async with get_session() as db:
        artefacto = await artefacto_service.get_ultimo_por_tipo(
            db,
            feature_id=uuid.UUID(feature_id),
            tipo=TipoArtefacto.SE_DIAG,
        )
        return _ser(artefacto)


@mcp.tool()
async def comprension_leer(
    feature_id: str,
) -> dict | None:
    """
    Lee el artefacto de comprensión (SE_COMP) más reciente de una feature.

    Usado por Grafo 1 al arrancar para cargar el contexto de comprensión
    aprobado por el PO en la Fase 1 de Grafo 0.

    Respuesta: ArtefactoMemoriaRead
      { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
      null si no existe aún.
    """
    async with get_session() as db:
        artefacto = await artefacto_service.get_ultimo_por_tipo(
            db,
            feature_id=uuid.UUID(feature_id),
            tipo=TipoArtefacto.SE_COMP,
        )
        return _ser(artefacto)
