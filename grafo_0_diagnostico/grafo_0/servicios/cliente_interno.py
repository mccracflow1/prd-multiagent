"""Cliente HTTP interno — señaliza transiciones de estado al API Backend (FR-013, FR-020).

Spec: T040

Funciones:
- señalizar_estado_elicitando(feature_id): POST /internal/features/{fid}/estado
- actualizar_idea_feature(feature_id, titulo_idea, descripcion_idea): PATCH /internal/features/{fid}/idea
- marcar_interrupt_procesado(interrupt_id): PUT /interrupts/{interrupt_id}
    Marca un interrupt como PROCESADO. Reemplaza la tool MCP inexistente
    interrupt_hitl_marcar_respondido (FR-024 — primera-en-llegar-gana).

Todas usan tenacity retry 3× exponential backoff y emiten GRAFO_ERROR via WS en
fallo persistente.
"""
from __future__ import annotations

import httpx
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from grafo_0.config import get_settings
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

# Excepciones de red que justifican reintento
_RETRYABLE = (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def señalizar_estado_elicitando(feature_id: str) -> None:
    """POST /internal/features/{feature_id}/estado con estado=ELICITANDO.

    Emite GRAFO_ERROR via WS en fallo persistente.
    """
    settings = get_settings()
    log = logger.bind(feature_id=feature_id, nodo="señalizar_estado_elicitando")
    log.info("cliente_interno.señalizar_elicitando.INICIADO")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{settings.api_backend_url}/internal/features/{feature_id}/estado",
                json={"estado_flujo_feature": "ELICITANDO"},
                headers={"X-Service-Token": settings.service_token},
            )
            resp.raise_for_status()
        log.info("cliente_interno.señalizar_elicitando.COMPLETADO")
    except Exception as exc:
        log.error("cliente_interno.señalizar_elicitando.ERROR", error=str(exc))
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="señalizar_elicitando",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def actualizar_idea_feature(
    feature_id: str, titulo_idea: str, descripcion_idea: str
) -> None:
    """PATCH /internal/features/{feature_id}/idea — actualiza título y descripción (FR-020).

    Emite GRAFO_ERROR via WS en fallo persistente.
    """
    settings = get_settings()
    log = logger.bind(feature_id=feature_id, nodo="actualizar_idea_feature")
    log.info("cliente_interno.actualizar_idea.INICIADO")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(
                f"{settings.api_backend_url}/internal/features/{feature_id}/idea",
                json={"titulo_idea": titulo_idea, "descripcion_idea": descripcion_idea},
                headers={"X-Service-Token": settings.service_token},
            )
            resp.raise_for_status()
        log.info("cliente_interno.actualizar_idea.COMPLETADO")
    except Exception as exc:
        log.error("cliente_interno.actualizar_idea.ERROR", error=str(exc))
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="actualizar_idea_feature",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(_RETRYABLE),
    reraise=True,
)
async def marcar_interrupt_procesado(interrupt_id: str) -> bool:
    """PUT /interrupts/{interrupt_id} — marca el interrupt como PROCESADO (FR-024).

    Implementa la deduplicación primera-en-llegar-gana:
    - Retorna True  si el interrupt estaba ESPERANDO_RESPUESTA y fue marcado PROCESADO.
    - Retorna False si el interrupt ya estaba en otro estado (ya respondido por otro cliente).

    NOTA ARQUITECTÓNICA: el MCP Server no expone una tool para esta operación.
    El canal correcto es el API Backend (canal aplicación), que aplica la guarda
    de estado atómicamente vía interrupt_service.update().
    """
    settings = get_settings()
    log = logger.bind(interrupt_id=interrupt_id, nodo="marcar_interrupt_procesado")
    log.info("cliente_interno.marcar_interrupt_procesado.INICIADO")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Primero leemos el estado actual para implementar la guarda de deduplicación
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

            # Marcar como PROCESADO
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
