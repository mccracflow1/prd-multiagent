"""Unit tests for grafo_1.servicios.cliente_interno."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from pytest_httpx import HTTPXMock

from grafo_1.servicios.cliente_interno import marcar_interrupt_procesado, señalizar_gi_borrador

INTERRUPT_ID = "int-cli-1"
FEATURE_ID = "feat-cli"
API_URL = "http://test-backend"


def _mock_settings():
    s = MagicMock()
    s.api_backend_url = API_URL
    s.service_token = "svc-token"
    s.po_actor_id = "po-1"
    return s


# ---------------------------------------------------------------------------
# marcar_interrupt_procesado
# ---------------------------------------------------------------------------

class TestMarcarInterruptProcesado:
    @pytest.mark.asyncio
    async def test_returns_true_when_interrupt_is_esperando(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            method="GET",
            url=f"{API_URL}/interrupts/{INTERRUPT_ID}",
            json={"id": INTERRUPT_ID, "estado": "ESPERANDO_RESPUESTA"},
        )
        httpx_mock.add_response(
            method="PUT",
            url=f"{API_URL}/interrupts/{INTERRUPT_ID}",
            json={"id": INTERRUPT_ID, "estado": "PROCESADO"},
        )

        with patch("grafo_1.servicios.cliente_interno.get_settings", return_value=_mock_settings()):
            result = await marcar_interrupt_procesado(INTERRUPT_ID)

        assert result is True

    @pytest.mark.asyncio
    async def test_returns_false_when_not_found(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            method="GET",
            url=f"{API_URL}/interrupts/{INTERRUPT_ID}",
            status_code=404,
        )

        with patch("grafo_1.servicios.cliente_interno.get_settings", return_value=_mock_settings()):
            result = await marcar_interrupt_procesado(INTERRUPT_ID)

        assert result is False

    @pytest.mark.asyncio
    async def test_returns_false_when_already_processed(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            method="GET",
            url=f"{API_URL}/interrupts/{INTERRUPT_ID}",
            json={"id": INTERRUPT_ID, "estado": "PROCESADO"},
        )

        with patch("grafo_1.servicios.cliente_interno.get_settings", return_value=_mock_settings()):
            result = await marcar_interrupt_procesado(INTERRUPT_ID)

        assert result is False


# ---------------------------------------------------------------------------
# señalizar_gi_borrador
# ---------------------------------------------------------------------------

class TestSeñalizarGiBorrador:
    @pytest.mark.asyncio
    async def test_happy_path_patches_backend(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            method="PATCH",
            url=f"{API_URL}/internal/features/{FEATURE_ID}/estado",
            json={"ok": True},
        )

        with patch("grafo_1.servicios.cliente_interno.get_settings", return_value=_mock_settings()):
            await señalizar_gi_borrador(FEATURE_ID, "gi-art-1")

    @pytest.mark.asyncio
    async def test_broadcasts_error_and_reraises_on_http_error(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            method="PATCH",
            url=f"{API_URL}/internal/features/{FEATURE_ID}/estado",
            status_code=500,
        )

        with (
            patch("grafo_1.servicios.cliente_interno.get_settings", return_value=_mock_settings()),
            patch("grafo_1.servicios.cliente_interno.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            with pytest.raises(httpx.HTTPStatusError):
                await señalizar_gi_borrador(FEATURE_ID, "gi-art-1")

        mock_ws.broadcast.assert_awaited_once()
