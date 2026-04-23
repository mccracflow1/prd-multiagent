"""Tool PRD — solo Grafo 4.

Herramientas:
  prd_leer           — Sub Consistencia lee todos los PRDs existentes al inicio
  prd_leer_uno       — lee un PRD específico por su ID
  prd_crear          — Sub Redactor escribe el PRD (paso secuencial final)
  prd_actualizar     — revisión puntual: workers actualizan secciones marcadas
  prd_aprobar        — LT aprueba el PRD; luego llamar hu_marcar_con_prd
  prd_guardar_feedback — LT registra feedback antes de solicitar reconstrucción

Respuesta de todas las herramientas: PRDRead
  { id, feature_id, contenido_markdown, conflictos_detectados,
    feedback_revision, estado, estado_feedback, version,
    aprobado_por, aprobado_en, creado_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...models.domain import EstadoPRD, EstadoFeedback
from ...services import prd_service
from ..instance import mcp
from ..serializer import _ser


@mcp.tool()
async def prd_leer(
    feature_id: str,
) -> list[dict]:
    """
    Grafo 4 — Sub Consistencia lee todos los PRDs existentes del feature al inicio.

    Retorna todos los PRDs (cualquier estado) para detectar duplicaciones,
    contradicciones y solapamientos con PRDs anteriores de la misma feature.

    Respuesta: lista de PRDRead
      [{ id, feature_id, contenido_markdown, conflictos_detectados,
         feedback_revision, estado, estado_feedback, version,
         aprobado_por, aprobado_en, creado_en }]
    """
    async with get_session() as db:
        prds = await prd_service.listar_por_feature(db, feature_id=uuid.UUID(feature_id))
        return _ser(prds)


@mcp.tool()
async def prd_crear(
    feature_id: str,
    hu_ids: list[str],
    contenido_markdown: str,
    conflictos_detectados: dict | None = None,
) -> dict:
    """
    Grafo 4 — Sub Redactor escribe el PRD (paso secuencial final de cada invocación).

    Estado inicial: EN_REVISION_LT (el LT debe aprobar con prd_aprobar).
    hu_ids: lista de UUIDs de las HistoriasUsuario cubiertas por este PRD.

    conflictos_detectados (opcional):
      { secciones: [{ seccion: str, descripcion: str }] }

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
    """
    async with get_session() as db:
        prd = await prd_service.create(
            db,
            obj_in={
                "feature_id": uuid.UUID(feature_id),
                "contenido_markdown": contenido_markdown,
                "conflictos_detectados": conflictos_detectados,
                "estado": EstadoPRD.EN_REVISION_LT,
            },
        )
        if hu_ids:
            await prd_service.asociar_historias(
                db,
                prd_id=prd.id,
                hu_ids=[uuid.UUID(hid) for hid in hu_ids],
            )
        prd = await prd_service.get(db, prd.id)
        return _ser(prd)


@mcp.tool()
async def prd_actualizar(
    prd_id: str,
    contenido_markdown: str,
    conflictos_detectados: dict | None = None,
) -> dict:
    """
    Grafo 4 — Revisión puntual: workers actualizan las secciones marcadas por el LT.

    Incrementa la versión y vuelve a estado EN_REVISION_LT para que el LT
    revise nuevamente. Solo actualiza contenido; no modifica las HUs asociadas.

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
    """
    async with get_session() as db:
        prd = await prd_service.get(db, uuid.UUID(prd_id))
        if not prd:
            raise ValueError(f"PRD {prd_id} no encontrado.")
        prd = await prd_service.update(
            db,
            id=uuid.UUID(prd_id),
            obj_in={
                "contenido_markdown": contenido_markdown,
                "conflictos_detectados": conflictos_detectados,
                "estado": EstadoPRD.EN_REVISION_LT,
                "version": prd.version + 1,
            },
        )
        return _ser(prd)


@mcp.tool()
async def prd_aprobar(
    prd_id: str,
    aprobado_por: str,
) -> dict:
    """
    Grafo 4 — Tras aprobación del LT, marca el PRD como APROBADO.

    Llamar hu_marcar_con_prd a continuación para marcar las HUs como CON_PRD.
    aprobado_por: UUID del usuario LT que aprobó.

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
    """
    async with get_session() as db:
        prd = await prd_service.aprobar(
            db,
            id=uuid.UUID(prd_id),
            aprobado_por=uuid.UUID(aprobado_por),
        )
        if not prd:
            raise ValueError(f"PRD {prd_id} no encontrado.")
        return _ser(prd)


@mcp.tool()
async def prd_leer_uno(
    prd_id: str,
) -> dict | None:
    """
    Lee un PRD específico por su ID.

    Usado por el Orquestador de Grafo 4 tras crear el PRD para leer el
    resultado completo, o por el LT para revisar un PRD concreto antes
    de aprobar o solicitar revisión.

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
      null si no existe.
    """
    async with get_session() as db:
        prd = await prd_service.get(db, uuid.UUID(prd_id))
        return _ser(prd)


@mcp.tool()
async def prd_guardar_feedback(
    prd_id: str,
    tipo: str,
    comentarios: str,
) -> dict:
    """
    Grafo 4 — Registra el feedback del LT sobre un PRD.

    Llamar cuando el LT elige "Revisión puntual" o "Reconstruir" para
    que el Orquestador tenga el detalle de los comentarios antes de
    relanzar los workers correspondientes.

    tipo: REVISION_PUNTUAL | RECONSTRUIR
    comentarios: texto libre con las observaciones del LT.

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
    """
    async with get_session() as db:
        prd = await prd_service.registrar_feedback(
            db,
            id=uuid.UUID(prd_id),
            tipo=EstadoFeedback(tipo),
            comentarios=comentarios,
        )
        if not prd:
            raise ValueError(f"PRD {prd_id} no encontrado.")
        return _ser(prd)
