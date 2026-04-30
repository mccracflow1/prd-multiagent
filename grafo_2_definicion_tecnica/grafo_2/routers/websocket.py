"""routers/websocket.py — WebSocket endpoint del Grafo 2."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from grafo_2.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/features/{feature_id}")
async def websocket_endpoint(websocket: WebSocket, feature_id: str) -> None:
    """WebSocket endpoint para seguimiento en tiempo real del Grafo 2.

    Al conectarse, si hay un interrupt activo se hace push inmediato
    (rehidratación del estado del portal tras un reload de página).
    """
    await websocket.accept()
    log = logger.bind(feature_id=feature_id)
    log.info("ws.aceptado")

    # Verificar interrupt activo para rehidratación
    interrupt_activo = None
    try:
        interrupt_activo = await leer_interrupt_activo(feature_id)
    except Exception as exc:
        log.warning("ws.interrupt_activo.error", error=str(exc))

    await ws_manager.connect(feature_id, websocket, interrupt_activo)

    try:
        while True:
            # Mantener la conexión viva — el cliente envía pings opcionales
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        log.info("ws.desconectado_por_cliente")
    except Exception as exc:
        log.warning("ws.error_inesperado", error=str(exc))
    finally:
        await ws_manager.disconnect(feature_id, websocket)
