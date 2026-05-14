"""Tests para el router de criterios."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestCriteriosRouter:
    """Tests para los endpoints de /criterios-gherkin."""

    @pytest.fixture
    def mock_criterio_service(self):
        """Mock del CriterioGherkinService."""
        with patch("backend.services.criterio_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_criterio_service):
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
        self, client: AsyncClient, mock_criterio_service: MagicMock, sample_criterio: dict
    ):
        """Test POST /criterios-gherkin/ retorna 201 CREATED."""
        mock_criterio_service.create = AsyncMock(return_value=sample_criterio)

        response = await client.post(
            "/criterios-gherkin/",
            json={
                "hu_id": sample_criterio["hu_id"],
                "escenario": "Given... When... Then...",
                "tipo": "HappyPath",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert "escenario" in data

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_criterio_service: MagicMock, sample_criterio: dict
    ):
        """Test GET /criterios-gherkin/ retorna 200 OK."""
        mock_criterio_service.list = AsyncMock(return_value=[sample_criterio])

        response = await client.get("/criterios-gherkin/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_criterio_service: MagicMock, sample_criterio: dict
    ):
        """Test GET /criterios-gherkin/{id} retorna 200 OK."""
        mock_criterio_service.get = AsyncMock(return_value=sample_criterio)
        cid = sample_criterio["id"]

        response = await client.get(f"/criterios-gherkin/{cid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == cid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_criterio_service: MagicMock):
        """Test GET /criterios-gherkin/{id} retorna 404 cuando no existe."""
        mock_criterio_service.get = AsyncMock(return_value=None)
        cid = str(uuid.uuid4())

        response = await client.get(f"/criterios-gherkin/{cid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_criterio_service: MagicMock, sample_criterio: dict
    ):
        """Test PUT /criterios-gherkin/{id} retorna 200 OK."""
        updated = {**sample_criterio, "escenario": "Given... When... Then... Actualizado"}
        mock_criterio_service.update = AsyncMock(return_value=updated)
        cid = sample_criterio["id"]

        response = await client.put(
            f"/criterios-gherkin/{cid}", json={"escenario": "Given... When... Then... Actualizado"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "Actualizado" in data["escenario"]

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_criterio_service: MagicMock):
        """Test DELETE /criterios-gherkin/{id} retorna 204 NO CONTENT."""
        mock_criterio_service.delete = AsyncMock(return_value=True)
        cid = str(uuid.uuid4())

        response = await client.delete(f"/criterios-gherkin/{cid}")

        assert response.status_code == 204