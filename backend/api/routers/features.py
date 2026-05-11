"""
CRUD + transiciones de estado para /features.
Implementa la máquina de estados descrita en docs/dominio/maquina-estados.mmd.
"""
import uuid
from datetime import datetime, timezone
import logging

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel

from ..dependencies import DbSession
from ...services import feature_service, sesion_service, artefacto_service, nfr_service, componente_service, adr_service, plan_service
from ...models.domain import EstadoFlujoFeature, TipoArtefacto
from ...schemas.domain import (
    FeatureCreate,
    FeatureRead,
    FeatureUpdate,
    FeatureEstadoUpdate,
    FeatureAprobacionGI,
    FeatureResumen,
    ArtefactoMemoriaRead,
    ComponenteTecnicoRead,
    ADRRead,
    NFRRead,
    PlanDesarrolloRead,
)
from ...config import settings

router = APIRouter(prefix="/features", tags=["Features"])


# ── CRUD BASE ────────────────────────────────────────────────────────────────

@router.post("/", response_model=FeatureRead, status_code=status.HTTP_201_CREATED)
async def crear_feature(data: FeatureCreate, db: DbSession):
    return await feature_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[FeatureRead])
async def listar_features(db: DbSession, proyecto_id: uuid.UUID | None = None, skip: int = 0, limit: int = 100):
    if proyecto_id:
        return await feature_service.listar_por_proyecto(db, proyecto_id=proyecto_id, skip=skip, limit=limit)
    return await feature_service.list(db, skip=skip, limit=limit)


@router.get("/{feature_id}", response_model=FeatureRead)
async def obtener_feature(feature_id: uuid.UUID, db: DbSession):
    obj = await feature_service.get(db, feature_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")
    return obj


@router.put("/{feature_id}", response_model=FeatureRead)
async def actualizar_feature(feature_id: uuid.UUID, data: FeatureUpdate, db: DbSession):
    obj = await feature_service.update(db, id=feature_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")
    return obj


@router.delete("/{feature_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_feature(feature_id: uuid.UUID, db: DbSession):
    ok = await feature_service.delete(db, id=feature_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")


# ── TRANSICIONES DE ESTADO ───────────────────────────────────────────────────

@router.patch("/{feature_id}/estado", response_model=FeatureRead)
async def transicionar_estado(
    feature_id: uuid.UUID,
    data: FeatureEstadoUpdate,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """
    Transiciones manuales (usuario PO o LT vía portal).
    Incluye disparos de grafos como BackgroundTasks.
    """
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    nuevo_estado = data.estado_flujo_feature
    estado_actual = feature.estado_flujo_feature

    # Validación especial para REQ_TECNICOS_APROBADOS (requiere DSR completo)
    # Se maneja en endpoint dedicado. Bloqueamos aquí.
    if nuevo_estado == EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Use PATCH /features/{id}/aprobar-gi para esta transición (requiere DSR checklist).",
        )

    extra: dict = {}
    if data.gi_artefacto_id:
        extra["gi_artefacto_id"] = data.gi_artefacto_id

    try:
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=nuevo_estado, extra=extra or None
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    # Efectos secundarios: cerrar sesión de elicitación
    if nuevo_estado == EstadoFlujoFeature.ELICITACION_COMPLETADA:
        await feature_service.cerrar_sesion_activa(db, feature_id=feature_id)

    # Auto-advance ELICITACION_COMPLETADA → GI_BORRADOR si giArtefactoId está presente
    if nuevo_estado == EstadoFlujoFeature.ELICITACION_COMPLETADA and data.gi_artefacto_id:
        try:
            feature = await feature_service.transicionar(
                db, id=feature_id, nuevo_estado=EstadoFlujoFeature.GI_BORRADOR
            )
        except ValueError:
            pass  # ya estaba en GI_BORRADOR

    # Auto-advance GI_BORRADOR → DEFINIENDO_REQ_TECNICOS y lanzar Grafo 2
    # El LT verá la feature ya en DEFINIENDO_REQ_TECNICOS con el grafo corriendo.
    if feature and feature.estado_flujo_feature == EstadoFlujoFeature.GI_BORRADOR:
        try:
            feature = await feature_service.transicionar(
                db, id=feature_id, nuevo_estado=EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS
            )
            proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""
            background_tasks.add_task(_lanzar_grafo_2_desde_features, str(feature_id), proyecto_id)
        except ValueError:
            pass  # ya estaba en DEFINIENDO_REQ_TECNICOS o posterior

    return feature


@router.patch("/{feature_id}/aprobar-gi", response_model=FeatureRead)
async def aprobar_gi_final(
    feature_id: uuid.UUID,
    data: FeatureAprobacionGI,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """
    GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS → GENERANDO_HU (auto).
    Requiere DSR checklist completo (6 ítems).
    Tras aprobar el GI Final lanza el Grafo 3 automáticamente.
    """
    if data.estado_flujo_feature != EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "estadoFlujo debe ser REQ_TECNICOS_APROBADOS")

    checklist = data.dsr_checklist
    campos_dsr = checklist.model_dump()
    fallidos = [k for k, v in campos_dsr.items() if not v]
    if fallidos:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            {"error": "DSR_INCOMPLETO", "items_fallidos": fallidos},
        )

    try:
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=EstadoFlujoFeature.REQ_TECNICOS_APROBADOS
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    # Auto-avance REQ_TECNICOS_APROBADOS → GENERANDO_HU + lanzar Grafo 3
    try:
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=EstadoFlujoFeature.GENERANDO_HU
        )
        proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""
        background_tasks.add_task(_lanzar_grafo_3_desde_features, str(feature_id), proyecto_id)
    except ValueError:
        pass  # ya estaba en GENERANDO_HU o posterior

    return feature


# ── LECTURA DE ARTEFACTOS DE AGENTE ──────────────────────────────────────────

@router.get("/{feature_id}/diagnostico")
async def get_diagnostico(feature_id: uuid.UUID, db: DbSession):
    diag = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.SE_DIAG)
    comp = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.SE_COMP)
    return {
        "diagnostico": ArtefactoMemoriaRead.model_validate(diag) if diag else None,
        "comprension": ArtefactoMemoriaRead.model_validate(comp) if comp else None,
    }


@router.get("/{feature_id}/diagnostico/historial")
async def get_diagnostico_historial(feature_id: uuid.UUID, db: DbSession):
    """Retorna todas las versiones de SE_DIAG y SE_COMP ordenadas de más antigua a más nueva.

    Usado por el frontend para reconstruir el hilo completo de la conversación al recargar.
    """
    diags = await artefacto_service.listar_versiones(db, feature_id=feature_id, tipo=TipoArtefacto.SE_DIAG)
    comps = await artefacto_service.listar_versiones(db, feature_id=feature_id, tipo=TipoArtefacto.SE_COMP)
    return {
        "diagnosticos": [ArtefactoMemoriaRead.model_validate(d) for d in diags],
        "comprensiones": [ArtefactoMemoriaRead.model_validate(c) for c in comps],
    }


@router.get("/{feature_id}/gi")
async def get_gi_final(feature_id: uuid.UUID, db: DbSession):
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_FINAL)
    if not gi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "GI Final no encontrado")
    return ArtefactoMemoriaRead.model_validate(gi)


@router.get("/{feature_id}/gi-borrador")
async def get_gi_borrador(feature_id: uuid.UUID, db: DbSession):
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_BORRADOR)
    if not gi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "GI Borrador no encontrado")
    return ArtefactoMemoriaRead.model_validate(gi)


@router.get("/{feature_id}/resumen", response_model=FeatureResumen)
async def get_resumen(feature_id: uuid.UUID, db: DbSession):
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_FINAL)
    componentes = await componente_service.listar_por_feature(db, feature_id=feature_id)
    adrs = await adr_service.listar_por_feature(db, feature_id=feature_id)
    nfrs = await nfr_service.listar_por_feature(db, feature_id=feature_id)
    plan = await plan_service.get_por_feature(db, feature_id=feature_id)
    return FeatureResumen(
        feature=FeatureRead.model_validate(feature),
        gi_final=ArtefactoMemoriaRead.model_validate(gi) if gi else None,
        componentes_tecnicos=[ComponenteTecnicoRead.model_validate(c) for c in componentes],
        adrs=[ADRRead.model_validate(a) for a in adrs],
        nfrs=[NFRRead.model_validate(n) for n in nfrs],
        plan_desarrollo=PlanDesarrolloRead.model_validate(plan) if plan else None,
    )


# ── RELANZAR GRAFO 0 ─────────────────────────────────────────────────────────

async def _lanzar_grafo_0(feature_id: str, titulo: str, descripcion: str, proyecto_id: str, lt_id: str) -> None:
    """Llama al endpoint POST /features/{id}/lanzar del Grafo 0 como BackgroundTask."""
    url = f"{settings.GRAFO0_URL}/features/{feature_id}/lanzar"
    payload = {
        "titulo_idea": titulo,
        "descripcion_idea": descripcion,
        "proyecto_id": proyecto_id,
        "lt_responsable_id": lt_id,
    }
    headers = {"X-Service-Token": settings.SERVICE_TOKEN}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
    except Exception as exc:
        import logging
        logging.getLogger(__name__).error("relanzar_grafo_0.ERROR feature_id=%s error=%s", feature_id, exc)


@router.post("/{feature_id}/relanzar-diagnostico", response_model=FeatureRead)
async def relanzar_diagnostico(
    feature_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """Re-lanza el Grafo 0 para una feature en estado DIAGNOSTICANDO.

    Útil tras un reset manual o cuando el grafo terminó sin avanzar de estado.
    """
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    if feature.estado_flujo_feature != EstadoFlujoFeature.DIAGNOSTICANDO:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"La feature debe estar en DIAGNOSTICANDO (estado actual: {feature.estado_flujo_feature})",
        )

    lt_id = str(feature.lt_responsable_id) if feature.lt_responsable_id else "00000000-0000-0000-0000-000000000000"
    background_tasks.add_task(
        _lanzar_grafo_0,
        str(feature_id),
        feature.titulo_idea,
        feature.descripcion_idea,
        str(feature.proyecto_id),
        lt_id,
    )
    return feature


# ── INICIAR DEFINICIÓN TÉCNICA (LT) ──────────────────────────────────────────

@router.post("/{feature_id}/iniciar-definicion-tecnica", response_model=FeatureRead)
async def iniciar_definicion_tecnica(
    feature_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """Relanza el Grafo 2 en caso de fallo o para forzar reinicio.

    Normalmente el Grafo 2 se lanza automáticamente al confirmar el cierre de
    elicitación (transición GI_BORRADOR → DEFINIENDO_REQ_TECNICOS automática).
    Este endpoint permite al LT relanzarlo si el grafo falló o se necesita reiniciar.
    Acepta la feature en GI_BORRADOR o DEFINIENDO_REQ_TECNICOS.
    """
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    estados_validos = {EstadoFlujoFeature.GI_BORRADOR, EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS}
    if feature.estado_flujo_feature not in estados_validos:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"La feature debe estar en GI_BORRADOR o DEFINIENDO_REQ_TECNICOS "
            f"(estado actual: {feature.estado_flujo_feature})",
        )

    # Avanzar a DEFINIENDO_REQ_TECNICOS si aún está en GI_BORRADOR
    if feature.estado_flujo_feature == EstadoFlujoFeature.GI_BORRADOR:
        try:
            feature = await feature_service.transicionar(
                db, id=feature_id, nuevo_estado=EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS
            )
        except ValueError as e:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""
    background_tasks.add_task(_lanzar_grafo_2_desde_features, str(feature_id), proyecto_id, feature.repo_url or None)

    return feature


async def _lanzar_grafo_2_desde_features(feature_id: str, proyecto_id: str = "", repo_url: str | None = None) -> None:
    """Llama al endpoint POST /features/{id}/lanzar del Grafo 2 como BackgroundTask."""
    url = f"{settings.GRAFO2_URL}/features/{feature_id}/lanzar"
    payload = {"feature_id": feature_id, "proyecto_id": proyecto_id, "repo_url": repo_url}
    headers = {"X-Service-Token": settings.SERVICE_TOKEN}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
    except Exception as exc:
        import logging
        logging.getLogger(__name__).error("iniciar_definicion_tecnica._lanzar_grafo_2.ERROR feature_id=%s error=%s", feature_id, exc)




async def _lanzar_grafo_3_desde_features(feature_id: str, proyecto_id: str = "") -> None:
    """Llama al endpoint POST /features/{id}/lanzar del Grafo 3 como BackgroundTask."""
    url = f"{settings.GRAFO3_URL}/features/{feature_id}/lanzar"
    payload = {"feature_id": feature_id, "proyecto_id": proyecto_id}
    headers = {"X-Service-Token": settings.SERVICE_TOKEN}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
    except Exception as exc:
        import logging
        logging.getLogger(__name__).error("iniciar_generacion_hu._lanzar_grafo_3.ERROR feature_id=%s error=%s", feature_id, exc)

# ── INICIAR GENERACIÓN HU (PO) ────────────────────────────────────────────────

@router.post("/{feature_id}/iniciar-generacion-hu", response_model=FeatureRead)
async def iniciar_generacion_hu(
    feature_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """El PO inicia la generación de Historias de Usuario (activa Grafo 3).

    Requiere que la feature esté en REQ_TECNICOS_APROBADOS.
    Transiciona a GENERANDO_HU y lanza el Grafo 3 en background.
    en GENERANDO_HU para que la pantalla S8 lo recoja cuando esté implementado.
    """
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    if feature.estado_flujo_feature != EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"La feature debe estar en REQ_TECNICOS_APROBADOS "
            f"(estado actual: {feature.estado_flujo_feature})",
        )

    try:
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=EstadoFlujoFeature.GENERANDO_HU
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""
    background_tasks.add_task(_lanzar_grafo_3_desde_features, str(feature_id), proyecto_id)

    return feature


# ── INICIAR GENERACIÓN PRD (PO/LT) ───────────────────────────────────────────


class IniciarGeneracionPRDRequest(BaseModel):
    hu_ids: list[uuid.UUID]


@router.post("/{feature_id}/iniciar-generacion-prd")
async def iniciar_generacion_prd(
    feature_id: uuid.UUID,
    data: IniciarGeneracionPRDRequest,
    db: DbSession,
):
    """PO o LT lanza la generación del PRD a partir de HUs aprobadas.

    Requiere que la feature esté en HU_APROBADAS.
    Llama al Grafo 4 de forma síncrona para obtener el prd_id, luego
    transiciona la feature a GENERANDO_PRD y devuelve el prd_id al portal.
    Si el Grafo 4 falla, la feature permanece en HU_APROBADAS (idempotente).
    """
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    if feature.estado_flujo_feature not in (
        EstadoFlujoFeature.HU_APROBADAS,
        EstadoFlujoFeature.GENERANDO_PRD,
    ):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"La feature debe estar en HU_APROBADAS "
            f"(estado actual: {feature.estado_flujo_feature})",
        )

    # Si la feature quedó en GENERANDO_PRD (p.ej. el Grafo 4 falló o fue interrumpido),
    # hacemos rollback a HU_APROBADAS antes de relanzar para que la transición sea válida.
    if feature.estado_flujo_feature == EstadoFlujoFeature.GENERANDO_PRD:
        try:
            await feature_service.transicionar(
                db, id=feature_id, nuevo_estado=EstadoFlujoFeature.HU_APROBADAS
            )
        except ValueError as e:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""
    hu_ids_str = [str(h) for h in data.hu_ids]

    # Llamar al Grafo 4 de forma síncrona — necesitamos prd_id en la respuesta.
    prd_id = await _lanzar_grafo_4_desde_features(
        feature_id=str(feature_id),
        hu_ids=hu_ids_str,
        proyecto_id=proyecto_id,
    )

    # Solo transicionamos si el grafo arrancó sin error.
    try:
        await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=EstadoFlujoFeature.GENERANDO_PRD
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    return {"status": "LANZADO", "prd_id": prd_id}


async def _lanzar_grafo_4_desde_features(
    feature_id: str,
    hu_ids: list[str],
    proyecto_id: str = "",
) -> str:
    """Llama al endpoint POST /prds/generar del Grafo 4 y devuelve el prd_id.

    A diferencia de los grafos 2 y 3 (fire-and-forget), esta función es
    síncrona porque el prd_id generado internamente por el Grafo 4 debe
    devolverse al portal para que pueda navegar a /generando-prd/{prd_id}.
    """
    url = f"{settings.GRAFO4_URL}/prds/generar"
    payload = {"feature_id": feature_id, "hu_ids": hu_ids, "proyecto_id": proyecto_id}
    headers = {"X-Service-Token": settings.SERVICE_TOKEN}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return data["prd_id"]
    except Exception as exc:
        logging.getLogger(__name__).error(
            "iniciar_generacion_prd._lanzar_grafo_4.ERROR feature_id=%s error=%s",
            feature_id,
            exc,
        )
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            f"Error al lanzar el Grafo 4: {exc}",
        )
