"""Router WebSocket — /ws/features/{feature_id}.

Spec: T022
- Acepta conexión WebSocket
- Registra en WebSocketManager
- FR-023: push del interrupt activo si existe (para clientes que reconectan)
- Consumer loop para detectar desconexión (las respuestas HITL van por HTTP POST)
- WS close code 1000 en terminación limpia
"""
from __future__ import annotations

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from grafo_0.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.websocket("/ws/features/{feature_id}")
async def websocket_feature(feature_id: str, ws: WebSocket) -> None:
    """Endpoint WebSocket para eventos del Grafo 0 en tiempo real.

    Al conectar:
    - Se acepta la conexión
    - Se busca un interrupt activo en MCP (FR-023: push inmediato al reconectar)
    - Se registra en WebSocketManager (con push de interrupt si existe)
    - Se entra en consumer loop (solo para detectar desconexión)

    Las respuestas HITL del PO NO llegan por este canal — van por
    POST /features/{feature_id}/hitl/responder.

    Al desconectar:
    - WebSocketManager elimina el socket
    - Close code 1000 en terminación limpia
    """
    await ws.accept()

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="ws_router",
    )
    log.info("ws.conexion_aceptada")

    # FR-023: leer interrupt activo ANTES de registrar para push inmediato
    interrupt_activo = None
    try:
        interrupt_activo = await leer_interrupt_activo(feature_id)
    except Exception as exc:
        log.warning("ws.interrupt_activo.error_lectura", error=str(exc))

    # Registrar en manager (y push del interrupt activo si existe)
    await ws_manager.connect(feature_id, ws, interrupt_activo)

    try:
        # Consumer loop: detecta desconexión del cliente.
        # Los mensajes entrantes se ignoran — las respuestas HITL van por HTTP.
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
