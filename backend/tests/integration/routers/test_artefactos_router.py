"""Tests para el router de artefactos."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestArtefactosRouter:
    """Tests para los endpoints de /artefactos-memoria."""

    @pytest.fixture
    def mock_artefacto_service(self):
        """Mock del ArtefactoMemoriaService."""
        with patch("backend.services.artefacto_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_artefacto_service):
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
        self, client: AsyncClient, mock_artefacto_service: MagicMock, sample_artefacto: dict
    ):
        """Test POST /artefactos-memoria/ retorna 201 CREATED."""
        mock_artefacto_service.create = AsyncMock(return_value=sample_artefacto)

        response = await client.post(
            "/artefactos-memoria/",
            json={
                "feature_id": sample_artefacto["feature_id"],
                "tipo_artefacto": "CODIGO",
                "contenido": "print('hello')",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tipo_artefacto"] == "CODIGO"

    @pytest.mark.asyncio
    async def test_upsert(
        self, client: AsyncClient, mock_artefacto_service: MagicMock, sample_artefacto: dict
    ):
        """Test POST /artefactos-memoria/upsert retorna 200 OK."""
        updated = {**sample_artefacto, "version": 2}
        mock_artefacto_service.upsert = AsyncMock(return_value=updated)

        response = await client.post(
            "/artefactos-memoria/upsert",
            json={
                "feature_id": sample_artefacto["feature_id"],
                "tipo_artefacto": "CODIGO",
                "contenido": "print('hello v2')",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["version"] == 2

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_artefacto_service: MagicMock, sample_artefacto: dict
    ):
        """Test GET /artefactos-memoria/ retorna 200 OK."""
        mock_artefacto_service.list = AsyncMock(return_value=[sample_artefacto])

        response = await client.get("/artefactos-memoria/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_artefacto_service: MagicMock, sample_artefacto: dict
    ):
        """Test GET /artefactos-memoria/{id} retorna 200 OK."""
        mock_artefacto_service.get = AsyncMock(return_value=sample_artefacto)
        aid = sample_artefacto["id"]

        response = await client.get(f"/artefactos-memoria/{aid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == aid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_artefacto_service: MagicMock):
        """Test GET /artefactos-memoria/{id} retorna 404 cuando no existe."""
        mock_artefacto_service.get = AsyncMock(return_value=None)
        aid = str(uuid.uuid4())

        response = await client.get(f"/artefactos-memoria/{aid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_artefacto_service: MagicMock, sample_artefacto: dict
    ):
        """Test PUT /artefactos-memoria/{id} retorna 200 OK."""
        updated = {**sample_artefacto, "contenido": "print('updated')"}
        mock_artefacto_service.update = AsyncMock(return_value=updated)
        aid = sample_artefacto["id"]

        response = await client.put(f"/artefactos-memoria/{aid}", json={"contenido": "print('updated')"})

        assert response.status_code == 200
        data = response.json()
        assert data["contenido"] == "print('updated')"

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_artefacto_service: MagicMock):
        """Test DELETE /artefactos-memoria/{id} retorna 204 NO CONTENT."""
        mock_artefacto_service.delete = AsyncMock(return_value=True)
        aid = str(uuid.uuid4())

        response = await client.delete(f"/artefactos-memoria/{aid}")

        assert response.status_code == 204