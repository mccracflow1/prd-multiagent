"""Tests para el router de ADRs."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app
from backend.models.domain import CapaADR


class TestADRsRouter:
    """Tests para los endpoints de /adrs."""

    @pytest.fixture
    def mock_adr_service(self):
        """Mock del ADRService."""
        with patch("backend.services.adr_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_adr_service):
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
        self, client: AsyncClient, mock_adr_service: MagicMock, sample_adr: dict
    ):
        """Test POST /adrs/ retorna 201 CREATED."""
        mock_adr_service.create = AsyncMock(return_value=sample_adr)

        response = await client.post(
            "/adrs/",
            json={
                "proyecto_id": sample_adr["proyecto_id"],
                "titulo": "ADR Test",
                "alcance": "GLOBAL",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["titulo"] == "ADR Test"

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_adr_service: MagicMock, sample_adr: dict
    ):
        """Test GET /adrs/ retorna 200 OK."""
        mock_adr_service.list = AsyncMock(return_value=[sample_adr])

        response = await client.get("/adrs/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_listar_por_alcance(
        self, client: AsyncClient, mock_adr_service: MagicMock, sample_adr: dict
    ):
        """Test GET /adrs/?feature_id= filtrado por alcance."""
        mock_adr_service.listar_por_feature = AsyncMock(return_value=[sample_adr])
        fid = str(uuid.uuid4())

        response = await client.get(f"/adrs/?feature_id={fid}")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        mock_adr_service.listar_por_feature.assert_called_once()

    @pytest.mark.asyncio
    async def test_consulta_por_capa(
        self, client: AsyncClient, mock_adr_service: MagicMock, sample_adr: dict
    ):
        """Test GET /adrs/consulta-capa retorna 200 OK."""
        mock_adr_service.consulta_por_capa = AsyncMock(return_value=[sample_adr])
        pid = sample_adr["proyecto_id"]

        response = await client.get(f"/adrs/consulta-capa?proyecto_id={pid}&capas=BACKEND,FRONTEND")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        mock_adr_service.consulta_por_capa.assert_called_once()

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_adr_service: MagicMock, sample_adr: dict
    ):
        """Test GET /adrs/{id} retorna 200 OK."""
        mock_adr_service.get = AsyncMock(return_value=sample_adr)
        aid = sample_adr["id"]

        response = await client.get(f"/adrs/{aid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == aid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_adr_service: MagicMock):
        """Test GET /adrs/{id} retorna 404 cuando no existe."""
        mock_adr_service.get = AsyncMock(return_value=None)
        aid = str(uuid.uuid4())

        response = await client.get(f"/adrs/{aid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_adr_service: MagicMock, sample_adr: dict
    ):
        """Test PUT /adrs/{id} retorna 200 OK."""
        updated = {**sample_adr, "titulo": "ADR Actualizado"}
        mock_adr_service.update = AsyncMock(return_value=updated)
        aid = sample_adr["id"]

        response = await client.put(f"/adrs/{aid}", json={"titulo": "ADR Actualizado"})

        assert response.status_code == 200
        data = response.json()
        assert data["titulo"] == "ADR Actualizado"

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_adr_service: MagicMock):
        """Test DELETE /adrs/{id} retorna 204 NO CONTENT."""
        mock_adr_service.delete = AsyncMock(return_value=True)
        aid = str(uuid.uuid4())

        response = await client.delete(f"/adrs/{aid}")

        assert response.status_code == 204