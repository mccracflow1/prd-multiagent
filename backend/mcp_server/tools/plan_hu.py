"""Tool Plan y HU — Grafos 3 y 4.

Herramientas:
  plan_crear        — Sub Planificador crea el PlanDesarrollo (secuencial)
  plan_leer         — lee el plan para el interrupt HITL con el PO
  plan_aprobar      — marca el plan como APROBADO (desbloquea generación paralela)
  hu_crear_batch    — workers generan HUs en paralelo con criterios Gherkin
  hu_leer           — lee HUs por plan o por IDs específicos
  hu_actualizar     — itera HUs marcadas EN_ITERACION por el PO
  hu_marcar_con_prd — tras aprobación de PRD, marca HUs como CON_PRD
  hu_limpiar_plan   — elimina todas las HUs de un plan antes de regenerar
  criterio_leer     — lee los criterios Gherkin de una HU

Respuestas:
  plan_*   → PlanDesarrolloRead
    { id, feature_id, componentes_desarrollo, total_hus_estimadas,
      estado, aprobado_por, aprobado_en, version }
  hu_*     → HistoriaUsuarioRead
    { id, plan_desarrollo_id, titulo, descripcion, worker_responsable,
      componente_desarrollo, estado, comentario_po, creada_en }
  criterio_leer → CriterioGherkinRead
    { id, hu_id, escenario, dado, cuando, entonces }
"""
from __future__ import annotations

import uuid
from typing import Any

from ...database import get_session
from ...models.domain import EstadoHU
from ...services import criterio_service, historia_service, plan_service
from ..instance import mcp
from ..serializer import _ser

# ─── Constantes ───────────────────────────────────────────────────────────────
_MSG_PLAN_NO_ENCONTRADO = "Plan {plan_id} no encontrado."
_MSG_HISTORIA_NO_ENCONTRADA = "Historia {hu_id} no encontrada."
_MSG_HU_LEER_PARAMS = "Proporcionar plan_desarrollo_id o hu_ids (no ambos vacíos)."


@mcp.tool()
async def plan_crear(
    feature_id: str,
    componentes_desarrollo: dict,
    total_hus_estimadas: int,
) -> dict:
    """
    Grafo 3 — Sub Planificador escribe el PlanDesarrollo (paso secuencial inicial).

    Ejecutar ANTES de lanzar los workers en paralelo. El PO aprueba el plan
    en el primer interrupt HITL (plan_aprobar) antes de que se generen las HUs.

    componentes_desarrollo esperado:
      {
        objetivos:   [str],
        componentes: [{ nombre: str, descripcion: str, hus_estimadas: int }]
      }

    Respuesta: PlanDesarrolloRead
      { id, feature_id, componentes_desarrollo, total_hus_estimadas,
        estado, aprobado_por, aprobado_en, version }
    """
    async with get_session() as db:
        plan = await plan_service.upsert(
            db,
            feature_id=uuid.UUID(feature_id),
            componentes_desarrollo=componentes_desarrollo,
            total_hus_estimadas=total_hus_estimadas,
        )
        return _ser(plan)


@mcp.tool()
async def plan_leer(
    feature_id: str,
) -> dict | None:
    """
    Lee el PlanDesarrollo más reciente de una feature.

    Usado por el Orquestador de Grafo 3 para mostrar el plan al PO en el
    interrupt HITL de PLAN_REVISION antes de generar las HUs.

    Respuesta: PlanDesarrolloRead
      { id, feature_id, componentes_desarrollo, total_hus_estimadas,
        estado, aprobado_por, aprobado_en, version }
      null si no existe plan.
    """
    async with get_session() as db:
        plan = await plan_service.get_por_feature(db, feature_id=uuid.UUID(feature_id))
        return _ser(plan)


@mcp.tool()
async def plan_aprobar(
    plan_id: str,
    aprobado_por: str | None = None,
) -> dict:
    """
    Grafo 3 — Marca el PlanDesarrollo como APROBADO tras el interrupt del PO.

    Desbloquea la generación paralela de HUs (Send API de LangGraph).
    aprobado_por: UUID del usuario PO que aprobó el plan (opcional).

    Respuesta: PlanDesarrolloRead
      { id, feature_id, componentes_desarrollo, total_hus_estimadas,
        estado, aprobado_por, aprobado_en, version }
    """
    async with get_session() as db:
        plan = await plan_service.aprobar(
            db,
            id=uuid.UUID(plan_id),
            aprobado_por=uuid.UUID(aprobado_por) if aprobado_por else None,
        )
        if not plan:
            raise ValueError(_MSG_PLAN_NO_ENCONTRADO.format(plan_id=plan_id))
        return _ser(plan)


@mcp.tool()
async def hu_crear_batch(
    plan_desarrollo_id: str,
    historias: list[dict],
) -> list[dict]:
    """
    Grafo 3 — Workers generan HUs en paralelo por componente del plan.

    Cada historia en la lista debe incluir:
      {
        titulo:                str,
        descripcion:           str,
        worker_responsable:    str,
        componente_desarrollo: str,
        criterios: [
          {
            escenario: "EXITOSO" | "ERROR" | "REGLA_NEGOCIO",
            dado:      str,
            cuando:    str,
            entonces:  str
          }
        ]
      }

    Mínimo 3 criterios por HU: uno EXITOSO + uno ERROR + uno REGLA_NEGOCIO.
    Las HUs se crean con estado=PENDIENTE_REVISION.

    Respuesta: lista de HistoriaUsuarioRead
      [{ id, plan_desarrollo_id, titulo, descripcion, worker_responsable,
         componente_desarrollo, estado, comentario_po, creada_en }]
    """
    resultados = []
    async with get_session() as db:
        for h in historias:
            criterios_raw = h.pop("criterios", [])
            historia = await historia_service.create(
                db,
                obj_in={
                    "plan_desarrollo_id": uuid.UUID(plan_desarrollo_id),
                    "estado": EstadoHU.PENDIENTE_REVISION,
                    **h,
                },
            )
            for c in criterios_raw:
                await criterio_service.create(
                    db,
                    obj_in={"hu_id": historia.id, **c},
                )
            historia = await historia_service.get(db, historia.id)
            resultados.append(_ser(historia))
    return resultados


@mcp.tool()
async def hu_leer(
    plan_desarrollo_id: str | None = None,
    hu_ids: list[str] | None = None,
) -> list[dict]:
    """
    Lee historias de usuario. Proporcionar exactamente uno de los parámetros.

    Modos de uso:
      - plan_desarrollo_id: trae todas las HUs del plan.
        (Sub Crítico en Grafo 3 para validar cobertura, Sub Consistencia en Grafo 4)
      - hu_ids: trae HUs específicas por sus IDs.
        (Orquestador en Grafo 4 para leer el batch asignado)

    Respuesta: lista de HistoriaUsuarioRead
      [{ id, plan_desarrollo_id, titulo, descripcion, worker_responsable,
         componente_desarrollo, estado, comentario_po, creada_en }]
    """
    async with get_session() as db:
        if hu_ids:
            historias = [
                await historia_service.get(db, uuid.UUID(hid)) for hid in hu_ids
            ]
            historias = [h for h in historias if h is not None]
        elif plan_desarrollo_id:
            historias = await historia_service.listar_por_plan(
                db, plan_desarrollo_id=uuid.UUID(plan_desarrollo_id)
            )
        else:
            raise ValueError(_MSG_HU_LEER_PARAMS)
        return _ser(historias)


@mcp.tool()
async def hu_actualizar(
    hu_id: str,
    titulo: str | None = None,
    descripcion: str | None = None,
    estado: str | None = None,
    comentario_po: str | None = None,
    criterios: list[dict] | None = None,
) -> dict:
    """
    Grafo 3 — Iteración: workers refinan HUs marcadas EN_ITERACION por el PO.

    Si se envían criterios, reemplaza TODOS los criterios existentes de la HU.
    criterios: [{ escenario, dado, cuando, entonces }]

    estado: BORRADOR | PENDIENTE_REVISION | APROBADA | EN_ITERACION | CON_PRD

    Respuesta: HistoriaUsuarioRead
      { id, plan_desarrollo_id, titulo, descripcion, worker_responsable,
        componente_desarrollo, estado, comentario_po, creada_en }
    """
    update_data: dict[str, Any] = {}
    if titulo is not None:
        update_data["titulo"] = titulo
    if descripcion is not None:
        update_data["descripcion"] = descripcion
    if estado is not None:
        update_data["estado"] = EstadoHU(estado)
    if comentario_po is not None:
        update_data["comentario_po"] = comentario_po

    async with get_session() as db:
        historia = await historia_service.update(
            db, id=uuid.UUID(hu_id), obj_in=update_data
        )
        if not historia:
            raise ValueError(_MSG_HISTORIA_NO_ENCONTRADA.format(hu_id=hu_id))
        if criterios is not None:
            existentes = await criterio_service.listar_por_hu(db, hu_id=uuid.UUID(hu_id))
            for c in existentes:
                await criterio_service.delete(db, id=c.id)
            for c in criterios:
                await criterio_service.create(
                    db, obj_in={"hu_id": uuid.UUID(hu_id), **c}
                )
        historia = await historia_service.get(db, uuid.UUID(hu_id))
        return _ser(historia)


@mcp.tool()
async def hu_marcar_con_prd(
    hu_ids: list[str],
) -> list[str]:
    """
    Grafo 4 — Tras aprobación del PRD por el LT, marca las HUs cubiertas como CON_PRD.

    Llamar DESPUÉS de prd_aprobar para completar el ciclo.
    Cuando todas las HUs de una feature tienen estado CON_PRD, el LT puede
    hacer la transición a LISTA_PARA_DESARROLLO.

    Respuesta: lista de IDs (str UUID) actualizados.
    """
    parsed_ids = [uuid.UUID(hid) for hid in hu_ids]
    async with get_session() as db:
        await historia_service.marcar_con_prd(db, hu_ids=parsed_ids)
    return hu_ids


@mcp.tool()
async def hu_limpiar_plan(
    plan_desarrollo_id: str,
) -> dict:
    """
    Grafo 3 — Limpia TODAS las HUs (y criterios Gherkin) de un plan antes de regenerar.

    Llamar al inicio de ronda 1 cuando el PO rechaza el plan o se inicia un nuevo
    ciclo de generación. Evita acumulación de HUs antiguas bajo el mismo plan_id.

    La eliminación de criterios es automática vía ON DELETE CASCADE en la BD.

    Respuesta: { plan_desarrollo_id, eliminadas }
    """
    async with get_session() as db:
        count = await historia_service.delete_por_plan(
            db, plan_desarrollo_id=uuid.UUID(plan_desarrollo_id)
        )
        return {"plan_desarrollo_id": plan_desarrollo_id, "eliminadas": count}


@mcp.tool()
async def criterio_leer(
    hu_id: str,
) -> list[dict]:
    """
    Lee todos los criterios Gherkin de una Historia de Usuario.

    Usado por Sub Crítico (Grafo 3) para verificar que cada HU tenga mínimo
    3 criterios: EXITOSO + ERROR + REGLA_NEGOCIO.
    También usado por Sub QA y Sub Consistencia en Grafo 4.

    Respuesta: lista de CriterioGherkinRead
      [{ id, hu_id, escenario, dado, cuando, entonces }]
    """
    async with get_session() as db:
        criterios = await criterio_service.listar_por_hu(
            db, hu_id=uuid.UUID(hu_id)
        )
        return _ser(criterios)
