"""Tool PRD — solo Grafo 4.

Herramientas:
  prd_leer             — Sub Consistencia lee todos los PRDs existentes al inicio
  prd_leer_uno         — lee un PRD específico por su ID
  prd_leer_por_feature — alias de prd_leer para compatibilidad con cliente Grafo 4
  prd_crear            — Sub Redactor escribe el PRD (paso secuencial final)
  prd_actualizar       — revisión puntual: workers actualizan secciones marcadas
  prd_aprobar          — LT aprueba el PRD; luego llamar hu_marcar_con_prd
  prd_guardar_feedback — LT registra feedback antes de solicitar reconstrucción

Respuesta de todas las herramientas: PRDRead
  { id, feature_id, contenido_markdown, conflictos_detectados,
    feedback_revision, estado, estado_feedback, version,
    aprobado_por, aprobado_en, creado_en }
"""
from __future__ import annotations

import json as _json
import uuid

from ...database import get_session
from ...models.domain import EstadoFeedback, EstadoPRD
from ...services import prd_service
from ..instance import mcp
from ..serializer import _ser

# ─── Constantes ───────────────────────────────────────────────────────────────
_ESTADO_ALIAS_GENERANDO = "GENERANDO"
_ESTADO_GENERANDO_REAL = "EN_CONSTRUCCION"
_MSG_PRD_NO_ENCONTRADO = "PRD {prd_id} no encontrado."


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
    contenido_markdown: str = "",
    conflictos_detectados: dict | None = None,
    id: str | None = None,
    titulo: str | None = None,  # informativo, no se persiste
) -> dict:
    """
    Grafo 4 — Crea un PRD (puede ser un registro inicial vacío o el PRD final completo).

    id (opcional): UUID deseado para el PRD. Si no se proporciona, se genera automáticamente.
    titulo (opcional): título descriptivo, solo informativo.
    contenido_markdown (opcional): contenido del PRD. Puede estar vacío en la creación inicial.
    Estado inicial: EN_CONSTRUCCION. Cambia a EN_REVISION_LT cuando el Grafo 4 llama prd_actualizar.

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
    """
    async with get_session() as db:
        obj_in: dict = {
            "feature_id": uuid.UUID(feature_id),
            "contenido_markdown": contenido_markdown,
            "estado": EstadoPRD.EN_CONSTRUCCION,
        }
        if id is not None:
            obj_in["id"] = uuid.UUID(id)
        if conflictos_detectados is not None:
            obj_in["conflictos_detectados"] = conflictos_detectados
        prd = await prd_service.create(db, obj_in=obj_in)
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
    contenido_markdown: str | None = None,
    conflictos_detectados: dict | None = None,
    conflictos_json: str | None = None,
    estado: str | None = None,
) -> dict:
    """
    Grafo 4 — Actualiza un PRD existente. Acepta actualizaciones parciales.

    contenido_markdown (opcional): nuevo contenido completo del PRD.
    conflictos_detectados (opcional): dict con conflictos, tiene precedencia sobre conflictos_json.
    conflictos_json (opcional): conflictos como JSON string (alternativa a conflictos_detectados).
    estado (opcional): "EN_CONSTRUCCION" | "GENERANDO" (alias) | "EN_REVISION_LT" | "APROBADO".
      "GENERANDO" es un alias de "EN_CONSTRUCCION".

    Incrementa la versión en cada actualización.

    Respuesta: PRDRead
      { id, feature_id, contenido_markdown, conflictos_detectados,
        feedback_revision, estado, estado_feedback, version,
        aprobado_por, aprobado_en, creado_en }
    """
    # Resolver conflictos: dict tiene precedencia sobre JSON string
    conflictos: dict | None = None
    if conflictos_detectados is not None:
        conflictos = conflictos_detectados
    elif conflictos_json is not None:
        try:
            conflictos = _json.loads(conflictos_json)
        except ValueError:
            conflictos = None

    # Resolver estado ("GENERANDO" es alias de "EN_CONSTRUCCION")
    estado_enum: EstadoPRD | None = None
    if estado is not None:
        estado_norm = _ESTADO_GENERANDO_REAL if estado == _ESTADO_ALIAS_GENERANDO else estado
        try:
            estado_enum = EstadoPRD(estado_norm)
        except ValueError:
            pass  # estado desconocido: se ignora silenciosamente

    obj_in: dict = {}
    if contenido_markdown is not None:
        obj_in["contenido_markdown"] = contenido_markdown
    if conflictos is not None:
        obj_in["conflictos_detectados"] = conflictos
    if estado_enum is not None:
        obj_in["estado"] = estado_enum

    async with get_session() as db:
        if obj_in:
            prd = await prd_service.actualizar(db, id=uuid.UUID(prd_id), obj_in=obj_in)
        else:
            prd = await prd_service.get(db, uuid.UUID(prd_id))
        if not prd:
            raise ValueError(_MSG_PRD_NO_ENCONTRADO.format(prd_id=prd_id))
        return _ser(prd)


@mcp.tool()
async def prd_leer_por_feature(
    feature_id: str,
) -> list[dict]:
    """
    Grafo 4 — Lee todos los PRDs existentes del feature.

    Alias de prd_leer para compatibilidad con el cliente del Grafo 4.

    Respuesta: lista de PRDRead
      [{ id, feature_id, contenido_markdown, conflictos_detectados,
         feedback_revision, estado, estado_feedback, version,
         aprobado_por, aprobado_en, creado_en }]
    """
    async with get_session() as db:
        prds = await prd_service.listar_por_feature(db, feature_id=uuid.UUID(feature_id))
        return _ser(prds)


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
            raise ValueError(_MSG_PRD_NO_ENCONTRADO.format(prd_id=prd_id))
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
            raise ValueError(_MSG_PRD_NO_ENCONTRADO.format(prd_id=prd_id))
        return _ser(prd)
