"""Tests for grafo_2.servicios.cliente_interno."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

import grafo_2.servicios.cliente_interno as _mod


def _make_settings(
    api_backend_url: str = "http://backend",
    service_token: str = "tok",
) -> MagicMock:
    s = MagicMock()
    s.api_backend_url = api_backend_url
    s.service_token = service_token
    return s


def _resp(status: int, json_data: dict) -> MagicMock:
    r = MagicMock()
    r.status_code = status
    r.json.return_value = json_data
    r.raise_for_status = MagicMock()
    return r


class TestMarcarInterruptProcesado:
    async def test_returns_true_when_procesado_ok(self, mocker) -> None:
        settings = _make_settings()
        mocker.patch("grafo_2.servicios.cliente_interno.get_settings", return_value=settings)

        get_resp = _resp(200, {"estado": "ESPERANDO_RESPUESTA"})
        put_resp = _resp(200, {})

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=get_resp)
        mock_client.put = AsyncMock(return_value=put_resp)

        with patch("grafo_2.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client):
            result = await _mod.marcar_interrupt_procesado("int-123")

        assert result is True
        mock_client.put.assert_awaited_once()

    async def test_returns_false_when_not_found(self, mocker) -> None:
        settings = _make_settings()
        mocker.patch("grafo_2.servicios.cliente_interno.get_settings", return_value=settings)

        get_resp = _resp(404, {})

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=get_resp)

        with patch("grafo_2.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client):
            result = await _mod.marcar_interrupt_procesado("int-404")

        assert result is False

    async def test_returns_false_when_already_processed(self, mocker) -> None:
        settings = _make_settings()
        mocker.patch("grafo_2.servicios.cliente_interno.get_settings", return_value=settings)

        get_resp = _resp(200, {"estado": "PROCESADO"})

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=get_resp)

        with patch("grafo_2.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client):
            result = await _mod.marcar_interrupt_procesado("int-dup")

        assert result is False

    async def test_raises_on_http_error(self, mocker) -> None:
        settings = _make_settings()
        mocker.patch("grafo_2.servicios.cliente_interno.get_settings", return_value=settings)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(side_effect=httpx.ConnectError("conn refused"))

        with patch("grafo_2.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(httpx.ConnectError):
                await _mod.marcar_interrupt_procesado("int-err")


class TestSenalizarGiFinalPendiente:
    async def test_success(self, mocker) -> None:
        settings = _make_settings()
        mocker.patch("grafo_2.servicios.cliente_interno.get_settings", return_value=settings)

        patch_resp = _resp(200, {})

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(return_value=patch_resp)

        with patch("grafo_2.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client):
            # Should not raise
            await _mod.señalizar_gi_final_pendiente("feat-1", "artefacto-1")

        mock_client.patch.assert_awaited_once()

    async def test_broadcasts_error_and_reraises_on_failure(self, mocker) -> None:
        settings = _make_settings()
        mocker.patch("grafo_2.servicios.cliente_interno.get_settings", return_value=settings)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(side_effect=httpx.ConnectError("down"))

        mock_ws_manager = AsyncMock()
        mock_ws_manager.broadcast = AsyncMock()

        with patch("grafo_2.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client), \
             patch("grafo_2.servicios.cliente_interno.ws_manager", mock_ws_manager):
            with pytest.raises(httpx.ConnectError):
                await _mod.señalizar_gi_final_pendiente("feat-1", "artefacto-1")

        # @retry retries 3 times — broadcast is called once per attempt
        assert mock_ws_manager.broadcast.await_count >= 1
