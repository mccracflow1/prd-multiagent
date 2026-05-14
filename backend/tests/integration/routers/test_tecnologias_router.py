"""Tests para el router de tecnologías."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestTecnologiasRouter:
    """Tests para los endpoints de /tecnologias."""

    @pytest.fixture
    def mock_tecnologia_service(self):
        """Mock del TecnologiaService."""
        with patch("backend.services.tecnologia_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_tecnologia_service):
        """Crea la app con el servicio mockeado."""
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
        self, client: AsyncClient, mock_tecnologia_service: MagicMock, sample_tecnologia: dict
    ):
        """Test POST /tecnologias/ retorna 201 CREATED."""
        mock_tecnologia_service.create = AsyncMock(return_value=sample_tecnologia)

        response = await client.post(
            "/tecnologias/",
            json={"nombre": "Python", "categoria": "Lenguaje"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "Python"

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_tecnologia_service: MagicMock, sample_tecnologia: dict
    ):
        """Test GET /tecnologias/ retorna 200 OK."""
        mock_tecnologia_service.list = AsyncMock(return_value=[sample_tecnologia])

        response = await client.get("/tecnologias/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["nombre"] == "Python"

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_tecnologia_service: MagicMock, sample_tecnologia: dict
    ):
        """Test GET /tecnologias/{id} retorna 200 OK."""
        mock_tecnologia_service.get = AsyncMock(return_value=sample_tecnologia)
        tid = sample_tecnologia["id"]

        response = await client.get(f"/tecnologias/{tid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == tid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_tecnologia_service: MagicMock):
        """Test GET /tecnologias/{id} retorna 404 cuando no existe."""
        mock_tecnologia_service.get = AsyncMock(return_value=None)
        tid = str(uuid.uuid4())

        response = await client.get(f"/tecnologias/{tid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_tecnologia_service: MagicMock, sample_tecnologia: dict
    ):
        """Test PUT /tecnologias/{id} retorna 200 OK."""
        updated = {**sample_tecnologia, "nombre": "Python 3.12"}
        mock_tecnologia_service.update = AsyncMock(return_value=updated)
        tid = sample_tecnologia["id"]

        response = await client.put(f"/tecnologias/{tid}", json={"nombre": "Python 3.12"})

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "Python 3.12"

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_tecnologia_service: MagicMock):
        """Test DELETE /tecnologias/{id} retorna 204 NO CONTENT."""
        mock_tecnologia_service.delete = AsyncMock(return_value=True)
        tid = str(uuid.uuid4())

        response = await client.delete(f"/tecnologias/{tid}")

        assert response.status_code == 204