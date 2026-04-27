"""Router WebSocket — ws://host:8003/ws/features/{feature_id}.

Idéntico en estructura a grafo_0/routers/websocket.py.
- Acepta la conexión WS
- FR-023: push del interrupt activo si existe (para clientes que reconectan)
- Consumer loop para detectar desconexión
- Las respuestas HITL van por HTTP POST /features/{fid}/hitl/responder
"""
from __future__ import annotations

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from grafo_1.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.websocket("/ws/features/{feature_id}")
async def websocket_feature(feature_id: str, ws: WebSocket) -> None:
    """Endpoint WebSocket para eventos del Grafo 1 en tiempo real.

    Al conectar:
    - Se acepta la conexión
    - Se busca interrupt activo en MCP (FR-023: push inmediato al reconectar)
    - Se registra en WebSocketManager
    - Se entra en consumer loop (solo para detectar desconexión)

    Las respuestas HITL NO llegan por este canal — van por
    POST /features/{feature_id}/hitl/responder.
    """
    await ws.accept()

    log = logger.bind(feature_id=feature_id, grafo="grafo_1", nodo="ws_router")
    log.info("ws.conexion_aceptada")

    # FR-023: leer interrupt activo ANTES de registrar para push inmediato
    interrupt_activo = None
    try:
        interrupt_activo = await leer_interrupt_activo(feature_id)
    except Exception as exc:
        log.warning("ws.interrupt_activo.error_lectura", error=str(exc))

    await ws_manager.connect(feature_id, ws, interrupt_activo)

    try:
        while True:
            data = await ws.receive_text()
            log.debug("ws.mensaje_cliente_ignorado", preview=data[:80] if data else "")
    except WebSocketDisconnect:
        log.info("ws.cliente_desconectado")
    except Exception as exc:
        log.warning("ws.error_inesperado", error=str(exc))
    finally:
        await ws_manager.disconnect(feature_id, ws)
        log.info("ws.registro_eliminado")
