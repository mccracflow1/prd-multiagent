"""WebSocketManager — gestión de conexiones WebSocket por feature_id.

Responsabilidades:
- connect(): acepta WS, lo registra, empuja interrupt activo si existe (FR-023)
- disconnect(): elimina WS de la lista
- broadcast(): envía evento a todos los sockets de una feature
- push_interrupt_activo(): empuja el interrupt activo al reconectar (FR-023)

Thread-safe con asyncio locks.
"""
from __future__ import annotations

import asyncio
import contextlib
from typing import TYPE_CHECKING, Any

import structlog
from fastapi import WebSocket

from grafo_0.transporte.evento_ws import EventoWS, TipoEventoWS, build_evento

if TYPE_CHECKING:
    pass

logger = structlog.get_logger(__name__)


class WebSocketManager:
    """Gestiona conexiones WebSocket agrupadas por feature_id."""

    def __init__(self) -> None:
        # feature_id → lista de WebSockets activos
        self._connections: dict[str, list[WebSocket]] = {}
        # Lock global para acceso concurrente
        self._lock = asyncio.Lock()

    async def connect(
        self,
        feature_id: str,
        ws: WebSocket,
        interrupt_activo: dict[str, Any] | None = None,
    ) -> None:
        """Registra la conexión y empuja el interrupt activo si existe (FR-023)."""
        async with self._lock:
            if feature_id not in self._connections:
                self._connections[feature_id] = []
            self._connections[feature_id].append(ws)

        log = logger.bind(feature_id=feature_id, grafo="grafo_0", nodo="ws_manager")
        log.info("ws.conectado", total_clientes=len(self._connections.get(feature_id, [])))

        # Actualizar métrica
        from grafo_0.observabilidad.metricas import ws_conexiones_activas

        ws_conexiones_activas.labels(grafo="grafo_0").inc()

        # FR-023: push de interrupt activo al conectar/reconectar
        if interrupt_activo:
            await self.push_interrupt_activo(feature_id, ws, interrupt_activo)

    async def disconnect(self, feature_id: str, ws: WebSocket) -> None:
        """Elimina la conexión WebSocket."""
        async with self._lock:
            if feature_id in self._connections:
                with contextlib.suppress(ValueError):
                    self._connections[feature_id].remove(ws)
                if not self._connections[feature_id]:
                    del self._connections[feature_id]

        logger.bind(feature_id=feature_id).info("ws.desconectado")

        from grafo_0.observabilidad.metricas import ws_conexiones_activas

        ws_conexiones_activas.labels(grafo="grafo_0").dec()

    async def broadcast(self, feature_id: str, evento: EventoWS) -> None:
        """Envía el evento a todos los WebSockets conectados para la feature."""
        from grafo_0.observabilidad.trazas import get_tracer

        tracer = get_tracer()
        with tracer.start_as_current_span("ws.broadcast") as span:
            span.set_attribute("ws.tipo_evento", evento.tipo_evento.value)
            span.set_attribute("ws.feature_id", feature_id)

            async with self._lock:
                sockets = list(self._connections.get(feature_id, []))

            span.set_attribute("ws.num_clients", len(sockets))

            if not sockets:
                logger.bind(feature_id=feature_id).debug(
                    "ws.broadcast.sin_clientes",
                    tipo_evento=evento.tipo_evento.value,
                )
                return

            mensaje = evento.to_json()
            disconnected: list[WebSocket] = []

            for socket in sockets:
                try:
                    await socket.send_text(mensaje)
                except Exception as exc:
                    logger.bind(feature_id=feature_id).warning(
                        "ws.broadcast.error_cliente",
                        error=str(exc),
                    )
                    disconnected.append(socket)

            # Limpiar sockets desconectados
            if disconnected:
                async with self._lock:
                    for dead_ws in disconnected:
                        with contextlib.suppress(ValueError):
                            self._connections.get(feature_id, []).remove(dead_ws)

            logger.bind(feature_id=feature_id).debug(
                "ws.broadcast.enviado",
                tipo_evento=evento.tipo_evento.value,
                clientes=len(sockets) - len(disconnected),
            )

    async def push_interrupt_activo(
        self,
        feature_id: str,
        ws: WebSocket,
        interrupt_activo: dict[str, Any],
    ) -> None:
        """Empuja el interrupt activo a un socket específico (FR-023)."""
        evento = build_evento(
            tipo=TipoEventoWS.INTERRUPT_HITL,
            feature_id=feature_id,
            payload={
                "interrupt_id": interrupt_activo.get("interrupt_id", ""),
                "tipo": interrupt_activo.get("tipo", ""),
                "estado": interrupt_activo.get("estado", "ESPERANDO_RESPUESTA"),
                "payload_interrupt": interrupt_activo.get("payload", {}),
            },
        )
        try:
            await ws.send_text(evento.to_json())
            logger.bind(feature_id=feature_id).info(
                "ws.interrupt_activo_pusheado",
                interrupt_id=interrupt_activo.get("interrupt_id"),
            )
        except Exception as exc:
            logger.bind(feature_id=feature_id).warning(
                "ws.interrupt_activo.error",
                error=str(exc),
            )

    async def close_feature_connections(self, feature_id: str, code: int = 1000) -> None:
        """Cierra todas las conexiones WS de una feature con el código dado."""
        async with self._lock:
            sockets = list(self._connections.get(feature_id, []))

        for socket in sockets:
            with contextlib.suppress(Exception):
                await socket.close(code=code)

        async with self._lock:
            self._connections.pop(feature_id, None)

    def get_connection_count(self, feature_id: str) -> int:
        """Retorna el número de conexiones activas para una feature."""
        return len(self._connections.get(feature_id, []))


# Singleton global del manager
ws_manager = WebSocketManager()
