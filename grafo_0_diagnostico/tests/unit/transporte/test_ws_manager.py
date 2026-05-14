"""Unit tests for grafo_0.transporte.ws_manager."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ws(fail_send: bool = False) -> MagicMock:
    ws = MagicMock()
    if fail_send:
        ws.send_text = AsyncMock(side_effect=RuntimeError("dead socket"))
    else:
        ws.send_text = AsyncMock()
    ws.close = AsyncMock()
    return ws


def _make_evento(tipo_value: str = "GRAFO_INICIADO") -> MagicMock:
    evento = MagicMock()
    evento.tipo_evento = MagicMock()
    evento.tipo_evento.value = tipo_value
    evento.to_json.return_value = '{"tipo":"GRAFO_INICIADO"}'
    return evento


# ---------------------------------------------------------------------------
# connect / disconnect / get_connection_count
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_connect_registers_socket():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with (
        patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric),
        patch.object(mgr, "push_interrupt_activo", new_callable=AsyncMock) as mock_push,
    ):
        await mgr.connect("feat-1", ws)

    assert mgr.get_connection_count("feat-1") == 1
    mock_push.assert_not_called()


@pytest.mark.asyncio
async def test_connect_pushes_interrupt_if_provided():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws()
    interrupt = {"id": "int-1", "tipo": "DIAGNOSTICO_REVISION"}

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with (
        patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric),
        patch.object(mgr, "push_interrupt_activo", new_callable=AsyncMock) as mock_push,
    ):
        await mgr.connect("feat-1", ws, interrupt_activo=interrupt)

    mock_push.assert_awaited_once_with("feat-1", ws, interrupt)


@pytest.mark.asyncio
async def test_disconnect_removes_socket():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric):
        await mgr.connect("feat-1", ws)
        await mgr.disconnect("feat-1", ws)

    assert mgr.get_connection_count("feat-1") == 0


@pytest.mark.asyncio
async def test_disconnect_removes_feature_key_when_empty():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric):
        await mgr.connect("feat-1", ws)
        await mgr.disconnect("feat-1", ws)

    assert "feat-1" not in mgr._connections


@pytest.mark.asyncio
async def test_disconnect_unknown_feature_is_noop():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric):
        # Should not raise
        await mgr.disconnect("unknown-feat", ws)


@pytest.mark.asyncio
async def test_get_connection_count_returns_zero_for_unknown():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    assert mgr.get_connection_count("no-such-feature") == 0


# ---------------------------------------------------------------------------
# broadcast
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_broadcast_sends_to_all_sockets():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws1, ws2 = _make_ws(), _make_ws()
    evento = _make_evento()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric):
        await mgr.connect("feat-1", ws1)
        await mgr.connect("feat-1", ws2)

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer):
        await mgr.broadcast("feat-1", evento)

    ws1.send_text.assert_awaited_once()
    ws2.send_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_broadcast_no_clients_is_noop():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    evento = _make_evento()

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer):
        await mgr.broadcast("feat-no-clients", evento)  # Should not raise


@pytest.mark.asyncio
async def test_broadcast_removes_dead_sockets():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws_good = _make_ws()
    ws_dead = _make_ws(fail_send=True)
    evento = _make_evento()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric):
        await mgr.connect("feat-1", ws_good)
        await mgr.connect("feat-1", ws_dead)

    mock_tracer = MagicMock()
    mock_span = MagicMock()
    mock_tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=mock_span)
    mock_tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)

    with patch("grafo_0.observabilidad.trazas.get_tracer", return_value=mock_tracer):
        await mgr.broadcast("feat-1", evento)

    # The dead socket should have been pruned
    remaining = mgr._connections.get("feat-1", [])
    assert ws_dead not in remaining


# ---------------------------------------------------------------------------
# push_interrupt_activo
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_push_interrupt_activo_sends_text():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws()
    interrupt = {"id": "int-99", "tipo": "DIAGNOSTICO_REVISION", "estado": "ESPERANDO_RESPUESTA", "payload": {}}

    mock_evento = MagicMock()
    mock_evento.to_json.return_value = '{"tipo":"INTERRUPT_HITL"}'

    with patch("grafo_0.transporte.ws_manager.build_evento", return_value=mock_evento):
        await mgr.push_interrupt_activo("feat-1", ws, interrupt)

    ws.send_text.assert_awaited_once_with('{"tipo":"INTERRUPT_HITL"}')


@pytest.mark.asyncio
async def test_push_interrupt_activo_handles_send_error():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws = _make_ws(fail_send=True)
    interrupt = {"id": "int-1"}

    mock_evento = MagicMock()
    mock_evento.to_json.return_value = "{}"

    with patch("grafo_0.transporte.ws_manager.build_evento", return_value=mock_evento):
        # Should not raise — errors are logged and suppressed
        await mgr.push_interrupt_activo("feat-1", ws, interrupt)


# ---------------------------------------------------------------------------
# close_feature_connections
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_close_feature_connections_calls_close():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    ws1, ws2 = _make_ws(), _make_ws()

    mock_metric = MagicMock()
    mock_metric.labels.return_value = MagicMock()

    with patch("grafo_0.observabilidad.metricas.ws_conexiones_activas", mock_metric):
        await mgr.connect("feat-1", ws1)
        await mgr.connect("feat-1", ws2)

    await mgr.close_feature_connections("feat-1", code=1001)

    ws1.close.assert_awaited_once_with(code=1001)
    ws2.close.assert_awaited_once_with(code=1001)
    assert mgr.get_connection_count("feat-1") == 0


@pytest.mark.asyncio
async def test_close_feature_connections_unknown_feature_is_noop():
    from grafo_0.transporte.ws_manager import WebSocketManager

    mgr = WebSocketManager()
    # Should not raise
    await mgr.close_feature_connections("non-existent")
