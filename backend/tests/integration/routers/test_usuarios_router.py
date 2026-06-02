"""Tests para el router de usuarios."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app
from backend.models.domain import RolUsuario


class TestUsuariosRouter:
    """Tests para los endpoints de /usuarios."""

    @pytest.fixture
    def mock_usuario_service(self):
        """Mock del UsuarioService."""
        with patch("backend.services.usuario_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_usuario_service):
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
        self, client: AsyncClient, mock_usuario_service: MagicMock, sample_usuario: dict
    ):
        """Test POST /usuarios/ retorna 201 CREATED."""
        mock_usuario_service.create = AsyncMock(return_value=sample_usuario)

        response = await client.post(
            "/usuarios/",
            json={
                "nombre": "Usuario Test",
                "email": "test@example.com",
                "rol": RolUsuario.PO.value,
                "password": "password123",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "Usuario Test"
        mock_usuario_service.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_usuario_service: MagicMock, sample_usuario: dict
    ):
        """Test GET /usuarios/ retorna 200 OK."""
        mock_usuario_service.list = AsyncMock(return_value=[sample_usuario])

        response = await client.get("/usuarios/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["nombre"] == "Usuario Test"

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_usuario_service: MagicMock, sample_usuario: dict
    ):
        """Test GET /usuarios/{id} retorna 200 OK."""
        mock_usuario_service.get = AsyncMock(return_value=sample_usuario)
        uid = sample_usuario["id"]

        response = await client.get(f"/usuarios/{uid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == uid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_usuario_service: MagicMock):
        """Test GET /usuarios/{id} retorna 404 cuando no existe."""
        mock_usuario_service.get = AsyncMock(return_value=None)
        uid = str(uuid.uuid4())

        response = await client.get(f"/usuarios/{uid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_usuario_service: MagicMock, sample_usuario: dict
    ):
        """Test PUT /usuarios/{id} retorna 200 OK."""
        updated = {**sample_usuario, "nombre": "Actualizado"}
        mock_usuario_service.update = AsyncMock(return_value=updated)
        uid = sample_usuario["id"]

        response = await client.put(f"/usuarios/{uid}", json={"nombre": "Actualizado"})

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "Actualizado"

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_usuario_service: MagicMock):
        """Test DELETE /usuarios/{id} retorna 204 NO CONTENT."""
        mock_usuario_service.delete = AsyncMock(return_value=True)
        uid = str(uuid.uuid4())

        response = await client.delete(f"/usuarios/{uid}")

        assert response.status_code == 204