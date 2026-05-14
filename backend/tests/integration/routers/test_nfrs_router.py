"""Tests para el router de NFRs."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestNFRsRouter:
    """Tests para los endpoints de /nfrs."""

    @pytest.fixture
    def mock_nfr_service(self):
        """Mock del NFRService."""
        with patch("backend.services.nfr_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_nfr_service):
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
        self, client: AsyncClient, mock_nfr_service: MagicMock, sample_nfr: dict
    ):
        """Test POST /nfrs/ retorna 201 CREATED."""
        mock_nfr_service.create = AsyncMock(return_value=sample_nfr)

        response = await client.post(
            "/nfrs/",
            json={
                "feature_id": sample_nfr["feature_id"],
                "tipo": "RENDIMIENTO",
                "metrica": "Tiempo de respuesta < 200ms",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tipo"] == "RENDIMIENTO"

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_nfr_service: MagicMock, sample_nfr: dict
    ):
        """Test GET /nfrs/ retorna 200 OK."""
        mock_nfr_service.list = AsyncMock(return_value=[sample_nfr])

        response = await client.get("/nfrs/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_nfr_service: MagicMock, sample_nfr: dict
    ):
        """Test GET /nfrs/{id} retorna 200 OK."""
        mock_nfr_service.get = AsyncMock(return_value=sample_nfr)
        nid = sample_nfr["id"]

        response = await client.get(f"/nfrs/{nid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == nid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_nfr_service: MagicMock):
        """Test GET /nfrs/{id} retorna 404 cuando no existe."""
        mock_nfr_service.get = AsyncMock(return_value=None)
        nid = str(uuid.uuid4())

        response = await client.get(f"/nfrs/{nid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_nfr_service: MagicMock, sample_nfr: dict
    ):
        """Test PUT /nfrs/{id} retorna 200 OK."""
        updated = {**sample_nfr, "metrica": "Tiempo < 100ms"}
        mock_nfr_service.update = AsyncMock(return_value=updated)
        nid = sample_nfr["id"]

        response = await client.put(f"/nfrs/{nid}", json={"metrica": "Tiempo < 100ms"})

        assert response.status_code == 200
        data = response.json()
        assert data["metrica"] == "Tiempo < 100ms"

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_nfr_service: MagicMock):
        """Test DELETE /nfrs/{id} retorna 204 NO CONTENT."""
        mock_nfr_service.delete = AsyncMock(return_value=True)
        nid = str(uuid.uuid4())

        response = await client.delete(f"/nfrs/{nid}")

        assert response.status_code == 204