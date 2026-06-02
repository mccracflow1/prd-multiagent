"""Tests para el router de sesiones."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestSesionesRouter:
    """Tests para los endpoints de /sesiones-elicitacion."""

    @pytest.fixture
    def mock_sesion_service(self):
        """Mock del SesionElicitacionService."""
        with patch("backend.services.sesion_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_sesion_service):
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
        self, client: AsyncClient, mock_sesion_service: MagicMock, sample_sesion: dict
    ):
        """Test POST /sesiones-elicitacion/ retorna 201 CREATED."""
        mock_sesion_service.create = AsyncMock(return_value=sample_sesion)

        response = await client.post(
            "/sesiones-elicitacion/",
            json={"feature_id": sample_sesion["feature_id"]},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["feature_id"] == sample_sesion["feature_id"]

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_sesion_service: MagicMock, sample_sesion: dict
    ):
        """Test GET /sesiones-elicitacion/ retorna 200 OK."""
        mock_sesion_service.list = AsyncMock(return_value=[sample_sesion])

        response = await client.get("/sesiones-elicitacion/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_sesion_service: MagicMock, sample_sesion: dict
    ):
        """Test GET /sesiones-elicitacion/{id} retorna 200 OK."""
        mock_sesion_service.get = AsyncMock(return_value=sample_sesion)
        sid = sample_sesion["id"]

        response = await client.get(f"/sesiones-elicitacion/{sid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_sesion_service: MagicMock):
        """Test GET /sesiones-elicitacion/{id} retorna 404 cuando no existe."""
        mock_sesion_service.get = AsyncMock(return_value=None)
        sid = str(uuid.uuid4())

        response = await client.get(f"/sesiones-elicitacion/{sid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_sesion_service: MagicMock, sample_sesion: dict
    ):
        """Test PUT /sesiones-elicitacion/{id} retorna 200 OK."""
        updated = {**sample_sesion, "estado": "CERRADA"}
        mock_sesion_service.update = AsyncMock(return_value=updated)
        sid = sample_sesion["id"]

        response = await client.put(f"/sesiones-elicitacion/{sid}", json={"estado": "CERRADA"})

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "CERRADA"

    @pytest.mark.asyncio
    async def test_cerrar_sesion(
        self, client: AsyncClient, mock_sesion_service: MagicMock, sample_sesion: dict
    ):
        """Test POST /sesiones-elicitacion/{id}/cerrar retorna 200 OK."""
        closed = {**sample_sesion, "estado": "CERRADA"}
        mock_sesion_service.cerrar = AsyncMock(return_value=closed)
        sid = sample_sesion["id"]

        response = await client.post(f"/sesiones-elicitacion/{sid}/cerrar")

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "CERRADA"
        mock_sesion_service.cerrar.assert_called_once()

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_sesion_service: MagicMock):
        """Test DELETE /sesiones-elicitacion/{id} retorna 204 NO CONTENT."""
        mock_sesion_service.delete = AsyncMock(return_value=True)
        sid = str(uuid.uuid4())

        response = await client.delete(f"/sesiones-elicitacion/{sid}")

        assert response.status_code == 204