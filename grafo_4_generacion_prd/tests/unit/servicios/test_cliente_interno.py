"""Unit tests for grafo_4.servicios.cliente_interno."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx


class TestMarcarInterruptProcesado:
    @pytest.mark.asyncio
    async def test_returns_true_on_200(self):
        from grafo_4.servicios.cliente_interno import marcar_interrupt_procesado
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()

        with patch("grafo_4.servicios.cliente_interno.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.patch = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=None)
            result = await marcar_interrupt_procesado.__wrapped__("int-1")
        assert result is True

    @pytest.mark.asyncio
    async def test_returns_false_on_404(self):
        from grafo_4.servicios.cliente_interno import marcar_interrupt_procesado
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        with patch("grafo_4.servicios.cliente_interno.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.patch = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=None)
            result = await marcar_interrupt_procesado.__wrapped__("int-1")
        assert result is False

    @pytest.mark.asyncio
    async def test_returns_false_on_409(self):
        from grafo_4.servicios.cliente_interno import marcar_interrupt_procesado
        mock_resp = MagicMock()
        mock_resp.status_code = 409
        with patch("grafo_4.servicios.cliente_interno.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.patch = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=None)
            result = await marcar_interrupt_procesado.__wrapped__("int-1")
        assert result is False

    @pytest.mark.asyncio
    async def test_raises_on_network_error(self):
        from grafo_4.servicios.cliente_interno import marcar_interrupt_procesado
        with patch("grafo_4.servicios.cliente_interno.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.patch = AsyncMock(side_effect=RuntimeError("network"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=None)
            with pytest.raises(RuntimeError):
                await marcar_interrupt_procesado.__wrapped__("int-1")


class TestNotificarPrdAprobado:
    @pytest.mark.asyncio
    async def test_success(self):
        from grafo_4.servicios.cliente_interno import notificar_prd_aprobado
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()
        with patch("grafo_4.servicios.cliente_interno.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.patch = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=None)
            await notificar_prd_aprobado.__wrapped__("prd-1", "feat-1")

    @pytest.mark.asyncio
    async def test_raises_and_broadcasts_on_error(self):
        from grafo_4.servicios.cliente_interno import notificar_prd_aprobado
        with (
            patch("grafo_4.servicios.cliente_interno.httpx.AsyncClient") as mock_cls,
            patch("grafo_4.servicios.cliente_interno.ws_manager") as mock_ws,
            patch("grafo_4.servicios.cliente_interno.payload_grafo_error", return_value={}),
        ):
            mock_client = AsyncMock()
            mock_client.patch = AsyncMock(side_effect=RuntimeError("fail"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_ws.broadcast = AsyncMock()
            with pytest.raises(RuntimeError):
                await notificar_prd_aprobado.__wrapped__("prd-1", "feat-1")
        assert mock_ws.broadcast.called
