"""routers/websocket.py — WebSocket endpoint del Grafo 4."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from grafo_4.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/prds/{prd_id}")
async def websocket_endpoint(websocket: WebSocket, prd_id: str) -> None:
    """WebSocket endpoint para seguimiento en tiempo real del Grafo 4.

    Al conectarse, si hay un interrupt activo se hace push inmediato
    (rehidratación del estado del portal tras un reload de página — FR-023).
    """
    await websocket.accept()
    log = logger.bind(prd_id=prd_id)
    log.info("ws.aceptado")

    # Verificar interrupt activo para rehidratación (FR-023)
    # prd_id actúa como feature_id semántico en la capa MCP de interrupts
    interrupt_activo = None
    try:
        interrupt_activo = await leer_interrupt_activo(prd_id)
    except Exception as exc:
        log.warning("ws.interrupt_activo.error", error=str(exc))

    await ws_manager.connect(prd_id, websocket, interrupt_activo)

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        log.info("ws.desconectado_por_cliente")
    except Exception as exc:
        log.warning("ws.error_inesperado", error=str(exc))
    finally:
        await ws_manager.disconnect(prd_id, websocket)
