"""Unit tests for grafo_3.servicios.cliente_interno."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest


class TestMarcarInterruptProcesado:
    @pytest.mark.asyncio
    async def test_returns_true_on_success(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(return_value=mock_resp)

        with (
            patch("grafo_3.servicios.cliente_interno.get_settings") as mock_settings,
            patch("grafo_3.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        ):
            settings = MagicMock()
            settings.api_backend_url = "http://api"
            settings.service_token = "token"
            mock_settings.return_value = settings

            from grafo_3.servicios.cliente_interno import marcar_interrupt_procesado
            result = await marcar_interrupt_procesado.__wrapped__("int-1")

        assert result is True

    @pytest.mark.asyncio
    async def test_returns_false_on_404(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 404

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(return_value=mock_resp)

        with (
            patch("grafo_3.servicios.cliente_interno.get_settings") as mock_settings,
            patch("grafo_3.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        ):
            settings = MagicMock()
            settings.api_backend_url = "http://api"
            settings.service_token = "token"
            mock_settings.return_value = settings

            from grafo_3.servicios.cliente_interno import marcar_interrupt_procesado
            result = await marcar_interrupt_procesado.__wrapped__("int-1")

        assert result is False

    @pytest.mark.asyncio
    async def test_returns_false_on_409(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 409

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(return_value=mock_resp)

        with (
            patch("grafo_3.servicios.cliente_interno.get_settings") as mock_settings,
            patch("grafo_3.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        ):
            settings = MagicMock()
            settings.api_backend_url = "http://api"
            settings.service_token = "token"
            mock_settings.return_value = settings

            from grafo_3.servicios.cliente_interno import marcar_interrupt_procesado
            result = await marcar_interrupt_procesado.__wrapped__("int-1")

        assert result is False

    @pytest.mark.asyncio
    async def test_reraises_on_connection_error(self):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(side_effect=httpx.ConnectError("refused"))

        with (
            patch("grafo_3.servicios.cliente_interno.get_settings") as mock_settings,
            patch("grafo_3.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
        ):
            settings = MagicMock()
            settings.api_backend_url = "http://api"
            settings.service_token = "token"
            mock_settings.return_value = settings

            from grafo_3.servicios.cliente_interno import marcar_interrupt_procesado
            with pytest.raises(httpx.ConnectError):
                await marcar_interrupt_procesado.__wrapped__("int-1")


class TestSeñalizarHuAprobadas:
    @pytest.mark.asyncio
    async def test_happy_path_no_raise(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(return_value=mock_resp)

        with (
            patch("grafo_3.servicios.cliente_interno.get_settings") as mock_settings,
            patch("grafo_3.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
            patch("grafo_3.servicios.cliente_interno.ws_manager") as mock_ws,
        ):
            settings = MagicMock()
            settings.api_backend_url = "http://api"
            settings.service_token = "token"
            mock_settings.return_value = settings
            mock_ws.broadcast = AsyncMock()

            from grafo_3.servicios.cliente_interno import señalizar_hu_aprobadas
            await señalizar_hu_aprobadas.__wrapped__("feat-1")  # must not raise

    @pytest.mark.asyncio
    async def test_broadcasts_error_and_reraises(self):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.patch = AsyncMock(side_effect=httpx.ConnectError("refused"))

        with (
            patch("grafo_3.servicios.cliente_interno.get_settings") as mock_settings,
            patch("grafo_3.servicios.cliente_interno.httpx.AsyncClient", return_value=mock_client),
            patch("grafo_3.servicios.cliente_interno.ws_manager") as mock_ws,
        ):
            settings = MagicMock()
            settings.api_backend_url = "http://api"
            settings.service_token = "token"
            mock_settings.return_value = settings
            mock_ws.broadcast = AsyncMock()

            from grafo_3.servicios.cliente_interno import señalizar_hu_aprobadas
            with pytest.raises(httpx.ConnectError):
                await señalizar_hu_aprobadas.__wrapped__("feat-1")

        assert mock_ws.broadcast.called
