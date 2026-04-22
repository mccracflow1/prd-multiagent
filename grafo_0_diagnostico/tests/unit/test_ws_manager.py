"""T044 — Unit tests for WebSocketManager.

Verifica:
- connect / disconnect / broadcast correctos
- multi-client: evento llega a todos los sockets
- reconnect push de interrupt activo (FR-023)
- close_feature_connections
- get_connection_count
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.transporte.evento_ws import EventoWS, TipoEventoWS, build_evento
from grafo_0.transporte.ws_manager import WebSocketManager

FEATURE_ID = "feat-ws-manager-test-001"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ws() -> MagicMock:
    """Crea un mock de WebSocket con send_text async."""
    ws = MagicMock()
    ws.send_text = AsyncMock()
    ws.close = AsyncMock()
    return ws


def _make_evento(tipo: TipoEventoWS = TipoEventoWS.GRAFO_INICIADO) -> EventoWS:
    return build_evento(tipo, FEATURE_ID)


# ---------------------------------------------------------------------------
# T044-A: connect registra la conexión
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_connect_registra_conexion() -> None:
    """connect() debe registrar el WS en la lista de conexiones de la feature."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        ws = _make_ws()

        await manager.connect(FEATURE_ID, ws)

        assert manager.get_connection_count(FEATURE_ID) == 1


@pytest.mark.asyncio
async def test_connect_multiples_sockets_misma_feature() -> None:
    """Varios connect() a la misma feature registran todos los sockets."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        ws1 = _make_ws()
        ws2 = _make_ws()
        ws3 = _make_ws()

        await manager.connect(FEATURE_ID, ws1)
        await manager.connect(FEATURE_ID, ws2)
        await manager.connect(FEATURE_ID, ws3)

        assert manager.get_connection_count(FEATURE_ID) == 3


# ---------------------------------------------------------------------------
# T044-B: disconnect elimina la conexión
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_disconnect_elimina_conexion() -> None:
    """disconnect() debe eliminar exactamente el WS de la lista."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        mock_metric.labels.return_value.dec = MagicMock()
        manager = WebSocketManager()
        ws = _make_ws()

        await manager.connect(FEATURE_ID, ws)
        assert manager.get_connection_count(FEATURE_ID) == 1

        await manager.disconnect(FEATURE_ID, ws)
        assert manager.get_connection_count(FEATURE_ID) == 0


@pytest.mark.asyncio
async def test_disconnect_elimina_solo_el_socket_correcto() -> None:
    """disconnect() de un socket no debe afectar otros sockets de la misma feature."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        mock_metric.labels.return_value.dec = MagicMock()
        manager = WebSocketManager()
        ws1 = _make_ws()
        ws2 = _make_ws()

        await manager.connect(FEATURE_ID, ws1)
        await manager.connect(FEATURE_ID, ws2)
        await manager.disconnect(FEATURE_ID, ws1)

        assert manager.get_connection_count(FEATURE_ID) == 1


@pytest.mark.asyncio
async def test_disconnect_sin_conexion_no_lanza_excepcion() -> None:
    """disconnect() de un WS que no está registrado no debe lanzar excepción."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.dec = MagicMock()
        manager = WebSocketManager()
        ws = _make_ws()

        # No conectado previamente — no debe fallar
        await manager.disconnect(FEATURE_ID, ws)


# ---------------------------------------------------------------------------
# T044-C: broadcast envía evento a todos los sockets de la feature
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_broadcast_envia_a_socket_unico() -> None:
    """broadcast() debe llamar send_text en el único socket conectado."""
    with (
        patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric,
        patch("grafo_0.observabilidad.trazas.get_tracer") as mock_tracer,
    ):
        mock_metric.labels.return_value.inc = MagicMock()
        # Mock tracer para no necesitar OTel
        mock_span = MagicMock()
        mock_span.__enter__ = MagicMock(return_value=mock_span)
        mock_span.__exit__ = MagicMock(return_value=False)
        mock_span.set_attribute = MagicMock()
        mock_tracer.return_value.start_as_current_span.return_value = mock_span

        manager = WebSocketManager()
        ws = _make_ws()
        await manager.connect(FEATURE_ID, ws)

        evento = _make_evento()
        await manager.broadcast(FEATURE_ID, evento)

        ws.send_text.assert_called_once()
        # Verifica que el JSON enviado contiene el tipo correcto
        sent = ws.send_text.call_args[0][0]
        import json
        data = json.loads(sent)
        assert data["tipo_evento"] == TipoEventoWS.GRAFO_INICIADO.value


@pytest.mark.asyncio
async def test_broadcast_envia_a_multiples_clientes() -> None:
    """broadcast() debe enviar el evento a TODOS los sockets de la feature."""
    with (
        patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric,
        patch("grafo_0.observabilidad.trazas.get_tracer") as mock_tracer,
    ):
        mock_metric.labels.return_value.inc = MagicMock()
        mock_span = MagicMock()
        mock_span.__enter__ = MagicMock(return_value=mock_span)
        mock_span.__exit__ = MagicMock(return_value=False)
        mock_span.set_attribute = MagicMock()
        mock_tracer.return_value.start_as_current_span.return_value = mock_span

        manager = WebSocketManager()
        ws1 = _make_ws()
        ws2 = _make_ws()
        ws3 = _make_ws()

        await manager.connect(FEATURE_ID, ws1)
        await manager.connect(FEATURE_ID, ws2)
        await manager.connect(FEATURE_ID, ws3)

        evento = _make_evento(TipoEventoWS.DIAGNOSTICO_LISTO)
        await manager.broadcast(FEATURE_ID, evento)

        ws1.send_text.assert_called_once()
        ws2.send_text.assert_called_once()
        ws3.send_text.assert_called_once()


@pytest.mark.asyncio
async def test_broadcast_sin_clientes_no_lanza_excepcion() -> None:
    """broadcast() sin conexiones activas debe silenciosamente no hacer nada."""
    with patch("grafo_0.observabilidad.trazas.get_tracer") as mock_tracer:
        mock_span = MagicMock()
        mock_span.__enter__ = MagicMock(return_value=mock_span)
        mock_span.__exit__ = MagicMock(return_value=False)
        mock_span.set_attribute = MagicMock()
        mock_tracer.return_value.start_as_current_span.return_value = mock_span

        manager = WebSocketManager()
        evento = _make_evento()

        # No debe lanzar excepción aunque no haya clientes
        await manager.broadcast(FEATURE_ID, evento)


@pytest.mark.asyncio
async def test_broadcast_no_afecta_otras_features() -> None:
    """broadcast() a feature A no debe enviar nada a feature B."""
    with (
        patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric,
        patch("grafo_0.observabilidad.trazas.get_tracer") as mock_tracer,
    ):
        mock_metric.labels.return_value.inc = MagicMock()
        mock_span = MagicMock()
        mock_span.__enter__ = MagicMock(return_value=mock_span)
        mock_span.__exit__ = MagicMock(return_value=False)
        mock_span.set_attribute = MagicMock()
        mock_tracer.return_value.start_as_current_span.return_value = mock_span

        manager = WebSocketManager()
        ws_a = _make_ws()
        ws_b = _make_ws()

        await manager.connect("feat-A", ws_a)
        await manager.connect("feat-B", ws_b)

        evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-A")
        await manager.broadcast("feat-A", evento)

        ws_a.send_text.assert_called_once()
        ws_b.send_text.assert_not_called()


# ---------------------------------------------------------------------------
# T044-D: push_interrupt_activo — FR-023 (reconnect push)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_push_interrupt_activo_envia_interrupt_hitl() -> None:
    """push_interrupt_activo() debe enviar un evento INTERRUPT_HITL al socket específico."""
    manager = WebSocketManager()
    ws = _make_ws()

    interrupt_activo = {
        "interrupt_id": "iid-123",
        "tipo": "DIAGNOSTICO_REVISION",
        "estado": "ESPERANDO_RESPUESTA",
        "payload": {"se_diag": {}},
    }

    await manager.push_interrupt_activo(FEATURE_ID, ws, interrupt_activo)

    ws.send_text.assert_called_once()
    import json
    data = json.loads(ws.send_text.call_args[0][0])
    assert data["tipo_evento"] == "INTERRUPT_HITL"
    assert data["payload"]["interrupt_id"] == "iid-123"
    assert data["payload"]["tipo"] == "DIAGNOSTICO_REVISION"


@pytest.mark.asyncio
async def test_connect_con_interrupt_activo_llama_push() -> None:
    """connect() con interrupt_activo debe automáticamente push al nuevo socket (FR-023)."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        ws = _make_ws()

        interrupt_activo = {
            "interrupt_id": "iid-456",
            "tipo": "COMPRENSION_REVISION",
            "estado": "ESPERANDO_RESPUESTA",
            "payload": {},
        }

        await manager.connect(FEATURE_ID, ws, interrupt_activo=interrupt_activo)

        # Debe haber enviado el interrupt activo al reconectar
        ws.send_text.assert_called_once()
        import json
        data = json.loads(ws.send_text.call_args[0][0])
        assert data["tipo_evento"] == "INTERRUPT_HITL"
        assert data["payload"]["interrupt_id"] == "iid-456"


@pytest.mark.asyncio
async def test_connect_sin_interrupt_activo_no_envia_nada() -> None:
    """connect() sin interrupt_activo NO debe enviar ningún mensaje al nuevo socket."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        ws = _make_ws()

        await manager.connect(FEATURE_ID, ws, interrupt_activo=None)

        ws.send_text.assert_not_called()


# ---------------------------------------------------------------------------
# T044-E: close_feature_connections cierra todos los sockets
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_close_feature_connections_cierra_todos() -> None:
    """close_feature_connections() debe cerrar todos los WS con el código dado."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        ws1 = _make_ws()
        ws2 = _make_ws()

        await manager.connect(FEATURE_ID, ws1)
        await manager.connect(FEATURE_ID, ws2)

        await manager.close_feature_connections(FEATURE_ID, code=1000)

        ws1.close.assert_called_once_with(code=1000)
        ws2.close.assert_called_once_with(code=1000)
        assert manager.get_connection_count(FEATURE_ID) == 0


@pytest.mark.asyncio
async def test_close_feature_connections_elimina_registro() -> None:
    """Tras close_feature_connections, el feature_id no debe quedar en el manager."""
    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        ws = _make_ws()

        await manager.connect(FEATURE_ID, ws)
        await manager.close_feature_connections(FEATURE_ID, code=1001)

        assert manager.get_connection_count(FEATURE_ID) == 0


# ---------------------------------------------------------------------------
# T044-F: thread-safety — múltiples conexiones concurrentes
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_conexiones_concurrentes_no_interfieren() -> None:
    """connect() concurrente no debe corromper el estado del manager."""
    import asyncio

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
        mock_metric.labels.return_value.inc = MagicMock()
        manager = WebSocketManager()
        sockets = [_make_ws() for _ in range(10)]

        await asyncio.gather(
            *[manager.connect(FEATURE_ID, ws) for ws in sockets]
        )

        assert manager.get_connection_count(FEATURE_ID) == 10

