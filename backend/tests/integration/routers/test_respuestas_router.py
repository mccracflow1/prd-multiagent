"""Tests para el router de respuestas."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestRespuestasRouter:
    """Tests para los endpoints de /respuestas-humano."""

    @pytest.fixture
    def mock_respuesta_service(self):
        """Mock del RespuestaHumanoService."""
        with patch("backend.services.respuesta_service") as mock:
            yield mock

    @pytest.fixture
    def mock_tanda_service(self):
        """Mock del TandaPreguntasService."""
        with patch("backend.services.tanda_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_respuesta_service, mock_tanda_service):
        """Crea la app con los servicios mockeados."""
        return create_app()

    @pytest.fixture
    async def client(self, app) -> AsyncClient:
        """Cliente async para testing."""
        from httpx import ASGITransport
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_crear_201(
        self,
        client: AsyncClient,
        mock_respuesta_service: MagicMock,
        mock_tanda_service: MagicMock,
        sample_respuesta: dict,
    ):
        """Test POST /respuestas-humano/ retorna 201 CREATED."""
        mock_respuesta_service.create = AsyncMock(return_value=sample_respuesta)
        mock_tanda_service.marcar_respondida = AsyncMock()

        response = await client.post(
            "/respuestas-humano/",
            json={
                "tanda_id": sample_respuesta["tanda_id"],
                "contenido": "Respuesta de prueba",
                "rol": "PO",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["contenido"] == "Respuesta de prueba"
        mock_tanda_service.marcar_respondida.assert_called_once()

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_respuesta_service: MagicMock, sample_respuesta: dict
    ):
        """Test GET /respuestas-humano/{id} retorna 200 OK."""
        mock_respuesta_service.get = AsyncMock(return_value=sample_respuesta)
        rid = sample_respuesta["id"]

        response = await client.get(f"/respuestas-humano/{rid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == rid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_respuesta_service: MagicMock):
        """Test GET /respuestas-humano/{id} retorna 404 cuando no existe."""
        mock_respuesta_service.get = AsyncMock(return_value=None)
        rid = str(uuid.uuid4())

        response = await client.get(f"/respuestas-humano/{rid}")

        assert response.status_code == 404