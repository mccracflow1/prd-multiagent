"""cliente_interno.py — HTTP interno hacia el API Backend del Grafo 1."""
from __future__ import annotations

import httpx
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from grafo_1.config import get_settings
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_RETRYABLE = (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def marcar_interrupt_procesado(interrupt_id: str) -> bool:
    """PUT /interrupts/{interrupt_id} — marca el interrupt como PROCESADO (FR-024)."""
    settings = get_settings()
    log = logger.bind(interrupt_id=interrupt_id)
    log.info("cliente_interno.marcar_interrupt_procesado.INICIADO")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp_get = await client.get(
                f"{settings.api_backend_url}/interrupts/{interrupt_id}",
                headers={"X-Service-Token": settings.service_token},
            )
            if resp_get.status_code == 404:
                log.warning("cliente_interno.marcar_interrupt_procesado.NO_ENCONTRADO")
                return False

            resp_get.raise_for_status()
            interrupt_data = resp_get.json()
            estado_actual = interrupt_data.get("estado", "")

            if estado_actual != "ESPERANDO_RESPUESTA":
                log.info(
                    "cliente_interno.marcar_interrupt_procesado.DUPLICADO",
                    estado_actual=estado_actual,
                )
                return False

            resp_put = await client.put(
                f"{settings.api_backend_url}/interrupts/{interrupt_id}",
                json={"estado": "PROCESADO"},
                headers={"X-Service-Token": settings.service_token},
            )
            resp_put.raise_for_status()

        log.info("cliente_interno.marcar_interrupt_procesado.COMPLETADO")
        return True

    except Exception as exc:
        log.error("cliente_interno.marcar_interrupt_procesado.ERROR", error=str(exc))
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def señalizar_gi_borrador(feature_id: str, gi_artefacto_id: str) -> None:
    """PATCH /internal/features/{fid}/estado con ELICITACION_COMPLETADA."""
    settings = get_settings()
    log = logger.bind(feature_id=feature_id)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(
                f"{settings.api_backend_url}/internal/features/{feature_id}/estado",
                json={
                    "estado_flujo_feature": "ELICITACION_COMPLETADA",
                    "gi_artefacto_id": gi_artefacto_id,
                },
                headers={"X-Service-Token": settings.service_token},
            )
            resp.raise_for_status()
        log.info("cliente_interno.señalizar_gi_borrador.COMPLETADO")
    except Exception as exc:
        log.error("cliente_interno.señalizar_gi_borrador.ERROR", error=str(exc))
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="cliente_interno.señalizar_gi_borrador",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        raise
