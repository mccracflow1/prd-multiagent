"""Unit tests for grafo_0.servicios.cliente_interno."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest


def _make_settings():
    s = MagicMock()
    s.api_backend_url = "http://api-backend"
    s.service_token = "secret-token"
    return s


# ---------------------------------------------------------------------------
# señalizar_estado_elicitando
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_señalizar_estado_elicitando_success():
    from grafo_0.servicios.cliente_interno import señalizar_estado_elicitando

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        patch("grafo_0.servicios.cliente_interno.ws_manager"),
    ):
        await señalizar_estado_elicitando("feat-1")

    mock_client.post.assert_awaited_once()
    call_kwargs = mock_client.post.call_args
    assert "ELICITANDO" in str(call_kwargs)


@pytest.mark.asyncio
async def test_señalizar_estado_elicitando_broadcasts_error_on_failure():
    from grafo_0.servicios.cliente_interno import señalizar_estado_elicitando

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(side_effect=httpx.ConnectError("refused"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        patch("grafo_0.servicios.cliente_interno.ws_manager", mock_ws),
        patch("grafo_0.servicios.cliente_interno.build_evento", return_value=MagicMock()),
        pytest.raises(httpx.ConnectError),
    ):
        await señalizar_estado_elicitando("feat-1")

    mock_ws.broadcast.assert_awaited()


# ---------------------------------------------------------------------------
# actualizar_idea_feature
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_actualizar_idea_feature_success():
    from grafo_0.servicios.cliente_interno import actualizar_idea_feature

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.patch = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        patch("grafo_0.servicios.cliente_interno.ws_manager"),
    ):
        await actualizar_idea_feature("feat-1", "Nuevo título", "Nueva descripción")

    mock_client.patch.assert_awaited_once()
    body = mock_client.patch.call_args.kwargs.get("json") or mock_client.patch.call_args[1].get("json", {})
    assert body.get("titulo_idea") == "Nuevo título"


@pytest.mark.asyncio
async def test_actualizar_idea_feature_broadcasts_error_on_failure():
    from grafo_0.servicios.cliente_interno import actualizar_idea_feature

    mock_client = AsyncMock()
    mock_client.patch = AsyncMock(side_effect=httpx.TimeoutException("timed out"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        patch("grafo_0.servicios.cliente_interno.ws_manager", mock_ws),
        patch("grafo_0.servicios.cliente_interno.build_evento", return_value=MagicMock()),
        pytest.raises(httpx.TimeoutException),
    ):
        await actualizar_idea_feature("feat-1", "T", "D")

    mock_ws.broadcast.assert_awaited()


# ---------------------------------------------------------------------------
# marcar_interrupt_procesado
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_marcar_interrupt_procesado_returns_true_when_esperando():
    from grafo_0.servicios.cliente_interno import marcar_interrupt_procesado

    mock_get_resp = MagicMock()
    mock_get_resp.status_code = 200
    mock_get_resp.raise_for_status = MagicMock()
    mock_get_resp.json = MagicMock(return_value={"estado": "ESPERANDO_RESPUESTA"})

    mock_put_resp = MagicMock()
    mock_put_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_get_resp)
    mock_client.put = AsyncMock(return_value=mock_put_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await marcar_interrupt_procesado("int-123")

    assert result is True


@pytest.mark.asyncio
async def test_marcar_interrupt_procesado_returns_false_when_not_esperando():
    from grafo_0.servicios.cliente_interno import marcar_interrupt_procesado

    mock_get_resp = MagicMock()
    mock_get_resp.status_code = 200
    mock_get_resp.raise_for_status = MagicMock()
    mock_get_resp.json = MagicMock(return_value={"estado": "PROCESADO"})

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_get_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await marcar_interrupt_procesado("int-123")

    assert result is False


@pytest.mark.asyncio
async def test_marcar_interrupt_procesado_returns_false_on_404():
    from grafo_0.servicios.cliente_interno import marcar_interrupt_procesado

    mock_get_resp = MagicMock()
    mock_get_resp.status_code = 404

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_get_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("grafo_0.servicios.cliente_interno.get_settings", return_value=_make_settings()),
        patch("grafo_0.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await marcar_interrupt_procesado("int-404")

    assert result is False
