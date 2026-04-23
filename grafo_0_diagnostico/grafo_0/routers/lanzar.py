"""Router de lanzamiento — POST /features/{feature_id}/lanzar.

Recibe los datos de la feature desde el API Backend (canal aplicación)
y lanza el Grafo 0 como tarea asyncio no bloqueante.

Spec: T023 — integración lanzador + endpoint HTTP
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/features", tags=["lanzar"])


class LanzarGrafo0Request(BaseModel):
    """Cuerpo del request para lanzar el Grafo 0.

    Todos los campos provienen del API Backend, que los lee de PostgreSQL
    (canal aplicación). El grafo no los obtiene del MCP.
    """

    titulo_idea: str = Field(min_length=1, description="Título de la idea de software")
    descripcion_idea: str = Field(min_length=1, description="Descripción detallada de la idea")
    proyecto_id: str = Field(min_length=36, max_length=36, description="UUID del proyecto")
    lt_responsable_id: str = Field(min_length=36, max_length=36, description="UUID del Líder Técnico")


class LanzarGrafo0Response(BaseModel):
    status: Literal["LANZADO"]
    feature_id: str
    mensaje: str


@router.post(
    "/{feature_id}/lanzar",
    response_model=LanzarGrafo0Response,
    status_code=202,
    summary="Lanzar el Grafo 0 — Diagnóstico y Comprensión — para una feature",
)
async def lanzar_grafo(
    feature_id: str,
    body: LanzarGrafo0Request,
) -> LanzarGrafo0Response:
    """Lanza el Grafo 0 en background y retorna 202 Accepted inmediatamente.

    El grafo emite eventos via WebSocket (/features/{feature_id}/ws).
    Las interrupciones HITL se responden en POST /features/{feature_id}/hitl/responder.
    """
    from grafo_0.servicios.lanzador import lanzar_grafo_0

    lanzar_grafo_0(
        feature_id=feature_id,
        titulo_idea=body.titulo_idea,
        descripcion_idea=body.descripcion_idea,
        proyecto_id=body.proyecto_id,
        lt_responsable_id=body.lt_responsable_id,
    )

    return LanzarGrafo0Response(
        status="LANZADO",
        feature_id=feature_id,
        mensaje="Grafo 0 lanzado en background. Suscríbase al WebSocket para recibir eventos.",
    )
