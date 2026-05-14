"""Tests para el router de PRDs."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestPRDsRouter:
    """Tests para los endpoints de /prds."""

    @pytest.fixture
    def mock_prd_service(self):
        """Mock del PRDService."""
        with patch("backend.services.prd_service") as mock:
            yield mock

    @pytest.fixture
    def mock_historia_service(self):
        """Mock del HistoriaUsuarioService."""
        with patch("backend.services.historia_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_prd_service, mock_historia_service):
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
        self, client: AsyncClient, mock_prd_service: MagicMock, sample_prd: dict
    ):
        """Test POST /prds/ retorna 201 CREATED."""
        mock_prd_service.create = AsyncMock(return_value=sample_prd)
        mock_prd_service.asociar_historias = AsyncMock()

        response = await client.post(
            "/prds/",
            json={
                "feature_id": sample_prd["feature_id"],
                "titulo": "PRD Test",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["titulo"] == "PRD Test"

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_prd_service: MagicMock, sample_prd: dict
    ):
        """Test GET /prds/ retorna 200 OK."""
        mock_prd_service.list = AsyncMock(return_value=[sample_prd])

        response = await client.get("/prds/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_prd_service: MagicMock, sample_prd: dict
    ):
        """Test GET /prds/{id} retorna 200 OK."""
        mock_prd_service.get = AsyncMock(return_value=sample_prd)
        prd_id = sample_prd["id"]

        response = await client.get(f"/prds/{prd_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == prd_id

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_prd_service: MagicMock):
        """Test GET /prds/{id} retorna 404 cuando no existe."""
        mock_prd_service.get = AsyncMock(return_value=None)
        prd_id = str(uuid.uuid4())

        response = await client.get(f"/prds/{prd_id}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_prd_service: MagicMock, sample_prd: dict
    ):
        """Test PUT /prds/{id} retorna 200 OK."""
        updated = {**sample_prd, "titulo": "PRD Actualizado"}
        mock_prd_service.update = AsyncMock(return_value=updated)
        prd_id = sample_prd["id"]

        response = await client.put(f"/prds/{prd_id}", json={"titulo": "PRD Actualizado"})

        assert response.status_code == 200
        data = response.json()
        assert data["titulo"] == "PRD Actualizado"

    @pytest.mark.asyncio
    async def test_aprobar_lt(
        self,
        client: AsyncClient,
        mock_prd_service: MagicMock,
        mock_historia_service: MagicMock,
        sample_prd: dict,
    ):
        """Test PATCH /prds/{id}/estado para aprobación LT."""
        approved = {**sample_prd, "estado": "APROBADO", "historias": []}
        mock_prd_service.get = AsyncMock(return_value=sample_prd)
        mock_prd_service.aprobar = AsyncMock(return_value=approved)
        mock_historia_service.marcar_con_prd = AsyncMock()
        prd_id = sample_prd["id"]
        aprobado_por = str(uuid.uuid4())

        response = await client.patch(f"/prds/{prd_id}/estado?aprobado_por={aprobado_por}")

        assert response.status_code == 200
        mock_prd_service.aprobar.assert_called_once()
        mock_historia_service.marcar_con_prd.assert_called_once()

    @pytest.mark.asyncio
    async def test_guardar_feedback(
        self,
        client: AsyncClient,
        mock_prd_service: MagicMock,
        mock_historia_service: MagicMock,
        sample_prd: dict,
    ):
        """Test POST /prds/{id}/feedback retorna 200 OK."""
        updated = {**sample_prd, "estado": "REVISION_PUNTUAL"}
        mock_prd_service.get = AsyncMock(return_value=sample_prd)
        mock_prd_service.registrar_feedback = AsyncMock(return_value=updated)
        prd_id = sample_prd["id"]

        response = await client.post(
            f"/prds/{prd_id}/feedback",
            json={"tipo": "REVISION_PUNTUAL", "comentarios": "Necesita ajustes"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "REVISION_PUNTUAL"
        mock_prd_service.registrar_feedback.assert_called_once()

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_prd_service: MagicMock):
        """Test DELETE /prds/{id} retorna 204 NO CONTENT."""
        mock_prd_service.delete = AsyncMock(return_value=True)
        prd_id = str(uuid.uuid4())

        response = await client.delete(f"/prds/{prd_id}")

        assert response.status_code == 204