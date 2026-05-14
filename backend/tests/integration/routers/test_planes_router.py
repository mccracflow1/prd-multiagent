"""Tests para el router de planes de desarrollo."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestPlanesRouter:
    """Tests para los endpoints de /planes-desarrollo."""

    @pytest.fixture
    def mock_plan_service(self):
        """Mock del PlanDesarrolloService."""
        with patch("backend.services.plan_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_plan_service):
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
        self, client: AsyncClient, mock_plan_service: MagicMock, sample_plan: dict
    ):
        """Test POST /planes-desarrollo/ retorna 201 CREATED."""
        mock_plan_service.create = AsyncMock(return_value=sample_plan)

        response = await client.post(
            "/planes-desarrollo/",
            json={"feature_id": sample_plan["feature_id"]},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["feature_id"] == sample_plan["feature_id"]

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_plan_service: MagicMock, sample_plan: dict
    ):
        """Test GET /planes-desarrollo/ retorna 200 OK."""
        mock_plan_service.list = AsyncMock(return_value=[sample_plan])

        response = await client.get("/planes-desarrollo/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_plan_service: MagicMock, sample_plan: dict
    ):
        """Test GET /planes-desarrollo/{id} retorna 200 OK."""
        mock_plan_service.get = AsyncMock(return_value=sample_plan)
        pid = sample_plan["id"]

        response = await client.get(f"/planes-desarrollo/{pid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == pid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_plan_service: MagicMock):
        """Test GET /planes-desarrollo/{id} retorna 404 cuando no existe."""
        mock_plan_service.get = AsyncMock(return_value=None)
        pid = str(uuid.uuid4())

        response = await client.get(f"/planes-desarrollo/{pid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_plan_service: MagicMock, sample_plan: dict
    ):
        """Test PUT /planes-desarrollo/{id} retorna 200 OK."""
        updated = {**sample_plan, "estado": "APROBADO"}
        mock_plan_service.update = AsyncMock(return_value=updated)
        pid = sample_plan["id"]

        response = await client.put(f"/planes-desarrollo/{pid}", json={"estado": "APROBADO"})

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "APROBADO"

    @pytest.mark.asyncio
    async def test_aprobar(
        self, client: AsyncClient, mock_plan_service: MagicMock, sample_plan: dict
    ):
        """Test POST /planes-desarrollo/{id}/aprobar retorna 200 OK."""
        approved = {**sample_plan, "estado": "APROBADO", "aprobado_por": str(uuid.uuid4())}
        mock_plan_service.aprobar = AsyncMock(return_value=approved)
        pid = sample_plan["id"]
        aprobado_por = str(uuid.uuid4())

        response = await client.post(f"/planes-desarrollo/{pid}/aprobar?aprobado_por={aprobado_por}")

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "APROBADO"
        mock_plan_service.aprobar.assert_called_once()

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_plan_service: MagicMock):
        """Test DELETE /planes-desarrollo/{id} retorna 204 NO CONTENT."""
        mock_plan_service.delete = AsyncMock(return_value=True)
        pid = str(uuid.uuid4())

        response = await client.delete(f"/planes-desarrollo/{pid}")

        assert response.status_code == 204