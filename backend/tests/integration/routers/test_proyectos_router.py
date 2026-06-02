"""Tests para el router de proyectos."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestProyectosRouter:
    """Tests para los endpoints de /proyectos."""

    @pytest.fixture
    def mock_proyecto_service(self):
        """Mock del ProyectoService."""
        with patch("backend.services.proyecto_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_proyecto_service):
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
        self, client: AsyncClient, mock_proyecto_service: MagicMock, sample_proyecto: dict
    ):
        """Test POST /proyectos/ retorna 201 CREATED."""
        mock_proyecto_service.create = AsyncMock(return_value=sample_proyecto)

        response = await client.post(
            "/proyectos/",
            json={
                "nombre": "Proyecto Test",
                "descripcion": "Descripción de prueba",
                "propietario_id": sample_proyecto["propietario_id"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "Proyecto Test"
        mock_proyecto_service.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_proyecto_service: MagicMock, sample_proyecto: dict
    ):
        """Test GET /proyectos/ retorna 200 OK."""
        mock_proyecto_service.list = AsyncMock(return_value=[sample_proyecto])

        response = await client.get("/proyectos/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["nombre"] == "Proyecto Test"

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_proyecto_service: MagicMock, sample_proyecto: dict
    ):
        """Test GET /proyectos/{id} retorna 200 OK."""
        mock_proyecto_service.get = AsyncMock(return_value=sample_proyecto)
        pid = sample_proyecto["id"]

        response = await client.get(f"/proyectos/{pid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == pid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_proyecto_service: MagicMock):
        """Test GET /proyectos/{id} retorna 404 cuando no existe."""
        mock_proyecto_service.get = AsyncMock(return_value=None)
        pid = str(uuid.uuid4())

        response = await client.get(f"/proyectos/{pid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_proyecto_service: MagicMock, sample_proyecto: dict
    ):
        """Test PUT /proyectos/{id} retorna 200 OK."""
        updated = {**sample_proyecto, "nombre": "Actualizado"}
        mock_proyecto_service.update = AsyncMock(return_value=updated)
        pid = sample_proyecto["id"]

        response = await client.put(f"/proyectos/{pid}", json={"nombre": "Actualizado"})

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "Actualizado"

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_proyecto_service: MagicMock):
        """Test DELETE /proyectos/{id} retorna 204 NO CONTENT."""
        mock_proyecto_service.delete = AsyncMock(return_value=True)
        pid = str(uuid.uuid4())

        response = await client.delete(f"/proyectos/{pid}")

        assert response.status_code == 204