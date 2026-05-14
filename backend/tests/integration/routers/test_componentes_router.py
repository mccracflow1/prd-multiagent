"""Tests para el router de componentes técnicos."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestComponentesRouter:
    """Tests para los endpoints de /componentes-tecnicos."""

    @pytest.fixture
    def mock_componente_service(self):
        """Mock del ComponenteTecnicoService."""
        with patch("backend.services.componente_service") as mock:
            yield mock

    @pytest.fixture
    def mock_tecnologia_service(self):
        """Mock del TecnologiaService."""
        with patch("backend.services.tecnologia_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_componente_service, mock_tecnologia_service):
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
        self, client: AsyncClient, mock_componente_service: MagicMock, sample_componente: dict
    ):
        """Test POST /componentes-tecnicos/ retorna 201 CREATED."""
        mock_componente_service.create = AsyncMock(return_value=sample_componente)

        response = await client.post(
            "/componentes-tecnicos/",
            json={
                "feature_id": sample_componente["feature_id"],
                "nombre": "API REST",
                "descripcion": "Componente API",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "API REST"

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_componente_service: MagicMock, sample_componente: dict
    ):
        """Test GET /componentes-tecnicos/ retorna 200 OK."""
        mock_componente_service.list = AsyncMock(return_value=[sample_componente])

        response = await client.get("/componentes-tecnicos/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_componente_service: MagicMock, sample_componente: dict
    ):
        """Test GET /componentes-tecnicos/{id} retorna 200 OK."""
        mock_componente_service.get = AsyncMock(return_value=sample_componente)
        cid = sample_componente["id"]

        response = await client.get(f"/componentes-tecnicos/{cid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == cid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_componente_service: MagicMock):
        """Test GET /componentes-tecnicos/{id} retorna 404 cuando no existe."""
        mock_componente_service.get = AsyncMock(return_value=None)
        cid = str(uuid.uuid4())

        response = await client.get(f"/componentes-tecnicos/{cid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_componente_service: MagicMock, sample_componente: dict
    ):
        """Test PUT /componentes-tecnicos/{id} retorna 200 OK."""
        updated = {**sample_componente, "nombre": "API REST Actualizado"}
        mock_componente_service.update = AsyncMock(return_value=updated)
        cid = sample_componente["id"]

        response = await client.put(f"/componentes-tecnicos/{cid}", json={"nombre": "API REST Actualizado"})

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "API REST Actualizado"

    @pytest.mark.asyncio
    async def test_upsert(
        self, client: AsyncClient, mock_componente_service: MagicMock, sample_componente: dict
    ):
        """Test PUT /componentes-tecnicos/ upsert retorna 200 OK."""
        updated = {**sample_componente, "version": 2}
        mock_componente_service.upsert = AsyncMock(return_value=updated)

        response = await client.put(
            "/componentes-tecnicos/",
            json={
                "feature_id": sample_componente["feature_id"],
                "nombre": "API REST",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["version"] == 2

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_componente_service: MagicMock):
        """Test DELETE /componentes-tecnicos/{id} retorna 204 NO CONTENT."""
        mock_componente_service.delete = AsyncMock(return_value=True)
        cid = str(uuid.uuid4())

        response = await client.delete(f"/componentes-tecnicos/{cid}")

        assert response.status_code == 204