"""Tests para el router de historias de usuario."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app


class TestHistoriasRouter:
    """Tests para los endpoints de /historias-usuario."""

    @pytest.fixture
    def mock_historia_service(self):
        """Mock del HistoriaUsuarioService."""
        with patch("backend.services.historia_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_historia_service):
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
        self, client: AsyncClient, mock_historia_service: MagicMock, sample_historia: dict
    ):
        """Test POST /historias-usuario/ retorna 201 CREATED."""
        mock_historia_service.create = AsyncMock(return_value=sample_historia)

        response = await client.post(
            "/historias-usuario/",
            json={
                "plan_desarrollo_id": sample_historia["plan_desarrollo_id"],
                "titulo": "HU Test",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["titulo"] == "HU Test"

    @pytest.mark.asyncio
    async def test_listar_200(
        self, client: AsyncClient, mock_historia_service: MagicMock, sample_historia: dict
    ):
        """Test GET /historias-usuario/ retorna 200 OK."""
        mock_historia_service.list = AsyncMock(return_value=[sample_historia])

        response = await client.get("/historias-usuario/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_historia_service: MagicMock, sample_historia: dict
    ):
        """Test GET /historias-usuario/{id} retorna 200 OK."""
        mock_historia_service.get = AsyncMock(return_value=sample_historia)
        hid = sample_historia["id"]

        response = await client.get(f"/historias-usuario/{hid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == hid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_historia_service: MagicMock):
        """Test GET /historias-usuario/{id} retorna 404 cuando no existe."""
        mock_historia_service.get = AsyncMock(return_value=None)
        hid = str(uuid.uuid4())

        response = await client.get(f"/historias-usuario/{hid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_historia_service: MagicMock, sample_historia: dict
    ):
        """Test PATCH /historias-usuario/{id} retorna 200 OK."""
        updated = {**sample_historia, "estado": "APROBADA"}
        mock_historia_service.update = AsyncMock(return_value=updated)
        hid = sample_historia["id"]

        response = await client.patch(f"/historias-usuario/{hid}", json={"estado": "APROBADA"})

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "APROBADA"

    @pytest.mark.asyncio
    async def test_aprobar_por_po(
        self, client: AsyncClient, mock_historia_service: MagicMock, sample_historia: dict
    ):
        """Test PATCH /historias-usuario/{id} para revisión PO."""
        updated = {**sample_historia, "estado": "APROBADA", "comentario": "Aprobado por PO"}
        mock_historia_service.update = AsyncMock(return_value=updated)
        hid = sample_historia["id"]

        response = await client.patch(
            f"/historias-usuario/{hid}", json={"estado": "APROBADA", "comentario": "Aprobado por PO"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "APROBADA"
        mock_historia_service.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_historia_service: MagicMock):
        """Test DELETE /historias-usuario/{id} retorna 204 NO CONTENT."""
        mock_historia_service.delete = AsyncMock(return_value=True)
        hid = str(uuid.uuid4())

        response = await client.delete(f"/historias-usuario/{hid}")

        assert response.status_code == 204