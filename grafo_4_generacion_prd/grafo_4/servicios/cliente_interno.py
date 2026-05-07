"""servicios/cliente_interno.py — HTTP interno hacia el API Backend del Grafo 4."""
from __future__ import annotations

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from grafo_4.config import get_settings
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_RETRYABLE = (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def marcar_interrupt_procesado(interrupt_id: str) -> bool:
    """PATCH /interrupts/{interrupt_id}/procesar — marca el interrupt como PROCESADO (FR-024).

    UPDATE atomico WHERE estado='ESPERANDO_RESPUESTA' RETURNING id.
    Retorna True si fue marcado, False si ya estaba procesado o no existe.
    """
    settings = get_settings()
    log = logger.bind(interrupt_id=interrupt_id)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(
                f"{settings.api_backend_url}/interrupts/{interrupt_id}/procesar",
                headers={"X-Service-Token": settings.service_token},
            )
            if resp.status_code == 404:
                log.warning("cliente_interno.marcar_interrupt.NO_ENCONTRADO")
                return False
            if resp.status_code == 409:
                log.info("cliente_interno.marcar_interrupt.YA_PROCESADO")
                return False
            resp.raise_for_status()

        log.info("cliente_interno.marcar_interrupt.COMPLETADO")
        return True

    except Exception as exc:
        log.error("cliente_interno.marcar_interrupt.ERROR", error=str(exc))
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def notificar_prd_aprobado(prd_id: str, feature_id: str) -> None:
    """PATCH /internal/features/{feature_id}/prd-aprobado — notifica que el PRD fue aprobado.

    Permite al API Backend actualizar estado de la feature y enviar notificaciones.
    """
    settings = get_settings()
    log = logger.bind(prd_id=prd_id, feature_id=feature_id)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(
                f"{settings.api_backend_url}/internal/features/{feature_id}/prd-aprobado",
                json={"prd_id": prd_id},
                headers={"X-Service-Token": settings.service_token},
            )
            resp.raise_for_status()
        log.info("cliente_interno.notificar_prd_aprobado.COMPLETADO")

    except Exception as exc:
        log.error("cliente_interno.notificar_prd_aprobado.ERROR", error=str(exc))
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                prd_id=prd_id,
                payload=payload_grafo_error(
                    "cliente_interno.notificar_prd_aprobado", str(exc), 3
                ),
            ),
        )
        raise
