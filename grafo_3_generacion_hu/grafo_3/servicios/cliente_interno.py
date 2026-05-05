"""servicios/cliente_interno.py — HTTP interno hacia el API Backend del Grafo 3."""
from __future__ import annotations

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from grafo_3.config import get_settings
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_3.transporte.ws_manager import ws_manager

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

    UPDATE atomico WHERE estado=''ESPERANDO_RESPUESTA'' RETURNING id.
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
async def señalizar_hu_aprobadas(feature_id: str) -> None:
    """PATCH /internal/features/{fid}/estado con HU_APROBADAS."""
    settings = get_settings()
    log = logger.bind(feature_id=feature_id)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(
                f"{settings.api_backend_url}/internal/features/{feature_id}/estado",
                json={"estado_flujo_feature": "HU_APROBADAS"},
                headers={"X-Service-Token": settings.service_token},
            )
            resp.raise_for_status()
        log.info("cliente_interno.señalizar_hu_aprobadas.COMPLETADO")

    except Exception as exc:
        log.error("cliente_interno.señalizar_hu_aprobadas.ERROR", error=str(exc))
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error("cliente_interno.señalizar_hu_aprobadas", str(exc), 3),
            ),
        )
        raise
