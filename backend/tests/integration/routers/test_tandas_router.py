"""Tests para el router de tintas (tandas de preguntas)."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestTandasRouter:
    """Tests para los endpoints de /tandas-preguntas."""

    @pytest.fixture
    def mock_tanda_service(self):
        """Mock del TandaPreguntasService."""
        with patch("backend.services.tanda_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_tanda_service):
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
        self, client: AsyncClient, mock_tanda_service: MagicMock, sample_tanda: dict
    ):
        """Test POST /tandas-preguntas/ retorna 201 CREATED."""
        mock_tanda_service.create = AsyncMock(return_value=sample_tanda)

        response = await client.post(
            "/tandas-preguntas/",
            json={
                "sesion_id": sample_tanda["sesion_id"],
                "numero_ronda": 1,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["numero_ronda"] == 1

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_tanda_service: MagicMock, sample_tanda: dict
    ):
        """Test GET /tandas-preguntas/ retorna 200 OK."""
        mock_tanda_service.list = AsyncMock(return_value=[sample_tanda])

        response = await client.get("/tandas-preguntas/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_tanda_service: MagicMock, sample_tanda: dict
    ):
        """Test GET /tandas-preguntas/{id} retorna 200 OK."""
        mock_tanda_service.get = AsyncMock(return_value=sample_tanda)
        tid = sample_tanda["id"]

        response = await client.get(f"/tandas-preguntas/{tid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == tid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_tanda_service: MagicMock):
        """Test GET /tandas-preguntas/{id} retorna 404 cuando no existe."""
        mock_tanda_service.get = AsyncMock(return_value=None)
        tid = str(uuid.uuid4())

        response = await client.get(f"/tandas-preguntas/{tid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_tanda_service: MagicMock, sample_tanda: dict
    ):
        """Test PUT /tandas-preguntas/{id} retorna 200 OK."""
        updated = {**sample_tanda, "numero_ronda": 2}
        mock_tanda_service.update = AsyncMock(return_value=updated)
        tid = sample_tanda["id"]

        response = await client.put(f"/tandas-preguntas/{tid}", json={"numero_ronda": 2})

        assert response.status_code == 200
        data = response.json()
        assert data["numero_ronda"] == 2

    @pytest.mark.asyncio
    async def test_actualizar_aportes(
        self, client: AsyncClient, mock_tanda_service: MagicMock, sample_tanda: dict
    ):
        """Test PUT /tandas-preguntas/{id}/actualizar-aportes retorna 200 OK."""
        aportes = {"workers": [{"worker_id": "1", "aporte": "test"}], "sub_critico": {"analisis": "test"}}
        updated = {**sample_tanda, "aportes_workers": aportes}
        mock_tanda_service.actualizar_aportes = AsyncMock(return_value=updated)
        tid = sample_tanda["id"]

        response = await client.put(f"/tandas-preguntas/{tid}/actualizar-aportes", json=aportes)

        assert response.status_code == 200
        data = response.json()
        assert data["aportes_workers"] == aportes

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_tanda_service: MagicMock):
        """Test DELETE /tandas-preguntas/{id} retorna 204 NO CONTENT."""
        mock_tanda_service.delete = AsyncMock(return_value=True)
        tid = str(uuid.uuid4())

        response = await client.delete(f"/tandas-preguntas/{tid}")

        assert response.status_code == 204