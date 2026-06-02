"""Servicio para lanzar grafos LangGraph como background tasks."""
from __future__ import annotations

import logging
from typing import Annotated

import httpx
from fastapi import Depends
from pydantic import BaseModel

from ..config import settings
from ..models.domain import EstadoFlujoFeature

logger = logging.getLogger(__name__)

ESTADOS_INTERNOS_PERMITIDOS: set[EstadoFlujoFeature] = {
    EstadoFlujoFeature.ELICITANDO,
    EstadoFlujoFeature.GI_FINAL_PENDIENTE,
    EstadoFlujoFeature.ELICITACION_COMPLETADA,
    EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS,
    EstadoFlujoFeature.HU_APROBADAS,
}

DEFAULT_TIMEOUT = 10.0
GRAFO4_TIMEOUT = 30.0


class GraphLaunchPayload(BaseModel):
    feature_id: str
    proyecto_id: str = ""
    repo_url: str | None = None


class GraphLauncherService:
    """Servicio para lanzar grafos LangGraph via HTTP."""

    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._client = http_client
        self._headers = {"X-Service-Token": settings.SERVICE_TOKEN}

    async def lanzar_grafo_0(
        self,
        feature_id: str,
        titulo: str,
        descripcion: str,
        proyecto_id: str,
        lt_id: str,
    ) -> None:
        url = f"{settings.GRAFO0_URL}/features/{feature_id}/lanzar"
        payload = {
            "titulo_idea": titulo,
            "descripcion_idea": descripcion,
            "proyecto_id": proyecto_id,
            "lt_responsable_id": lt_id,
        }
        try:
            resp = await self._client.post(url, json=payload, headers=self._headers, timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
        except Exception as exc:
            logger.error("GraphLauncher.lanzar_grafo_0.ERROR feature_id=%s error=%s", feature_id, exc)

    async def lanzar_grafo_1(self, feature_id: str, proyecto_id: str = "") -> None:
        url = f"{settings.GRAFO1_URL}/features/{feature_id}/lanzar"
        payload = GraphLaunchPayload(feature_id=feature_id, proyecto_id=proyecto_id).model_dump()
        try:
            resp = await self._client.post(url, json=payload, headers=self._headers, timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            logger.info("GraphLauncher.lanzar_grafo_1.OK feature_id=%s", feature_id)
        except Exception as exc:
            logger.error("GraphLauncher.lanzar_grafo_1.ERROR feature_id=%s error=%s", feature_id, exc)

    async def lanzar_grafo_2(
        self, feature_id: str, proyecto_id: str = "", repo_url: str | None = None
    ) -> None:
        url = f"{settings.GRAFO2_URL}/features/{feature_id}/lanzar"
        payload = GraphLaunchPayload(feature_id=feature_id, proyecto_id=proyecto_id, repo_url=repo_url).model_dump()
        try:
            resp = await self._client.post(url, json=payload, headers=self._headers, timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            logger.info("GraphLauncher.lanzar_grafo_2.OK feature_id=%s", feature_id)
        except Exception as exc:
            logger.error("GraphLauncher.lanzar_grafo_2.ERROR feature_id=%s error=%s", feature_id, exc)

    async def lanzar_grafo_3(self, feature_id: str, proyecto_id: str = "") -> None:
        url = f"{settings.GRAFO3_URL}/features/{feature_id}/lanzar"
        payload = {"feature_id": feature_id, "proyecto_id": proyecto_id}
        try:
            resp = await self._client.post(url, json=payload, headers=self._headers, timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            logger.info("GraphLauncher.lanzar_grafo_3.OK feature_id=%s", feature_id)
        except Exception as exc:
            logger.error("GraphLauncher.lanzar_grafo_3.ERROR feature_id=%s error=%s", feature_id, exc)

    async def lanzar_grafo_4(
        self, feature_id: str, hu_ids: list[str], proyecto_id: str = ""
    ) -> str:
        url = f"{settings.GRAFO4_URL}/prds/generar"
        payload = {"feature_id": feature_id, "hu_ids": hu_ids, "proyecto_id": proyecto_id}
        resp = await self._client.post(url, json=payload, headers=self._headers, timeout=GRAFO4_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        return data["prd_id"]


_http_client: httpx.AsyncClient | None = None


async def get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None:
        _http_client = httpx.AsyncClient()
    return _http_client


def get_graph_launcher(
    http_client: Annotated[httpx.AsyncClient, Depends(get_http_client)]
) -> GraphLauncherService:
    return GraphLauncherService(http_client)


GraphLauncher = Annotated[GraphLauncherService, Depends(get_graph_launcher)]
