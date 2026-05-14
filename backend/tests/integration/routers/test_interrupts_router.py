"""Tests para el router de interrupts (HITL)."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient

from backend.api.app import create_app
from backend.models.domain import EstadoInterruptHITL


class TestInterruptsRouter:
    """Tests para los endpoints de /interrupts y /features/{fid}/hitl/."""

    @pytest.fixture
    def mock_interrupt_service(self):
        """Mock del InterruptHITLService."""
        with patch("backend.services.interrupt_service") as mock:
            yield mock

    @pytest.fixture
    def app(self, mock_interrupt_service):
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
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test POST /interrupts/ retorna 201 CREATED."""
        mock_interrupt_service.create = AsyncMock(return_value=sample_interrupt)

        response = await client.post(
            "/interrupts/",
            json={
                "feature_id": sample_interrupt["feature_id"],
                "tipo": "PREGUNTA",
                "pregunta": "¿Está seguro?",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tipo"] == "PREGUNTA"

    @pytest.mark.asyncio
    async def test_obtener_200(
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test GET /interrupts/{id} retorna 200 OK."""
        mock_interrupt_service.get = AsyncMock(return_value=sample_interrupt)
        iid = sample_interrupt["id"]

        response = await client.get(f"/interrupts/{iid}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == iid

    @pytest.mark.asyncio
    async def test_obtener_404(self, client: AsyncClient, mock_interrupt_service: MagicMock):
        """Test GET /interrupts/{id} retorna 404 cuando no existe."""
        mock_interrupt_service.get = AsyncMock(return_value=None)
        iid = str(uuid.uuid4())

        response = await client.get(f"/interrupts/{iid}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_200(
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test PUT /interrupts/{id} retorna 200 OK."""
        updated = {**sample_interrupt, "pregunta": "¿Estás seguro?"}
        mock_interrupt_service.update = AsyncMock(return_value=updated)
        iid = sample_interrupt["id"]

        response = await client.put(f"/interrupts/{iid}", json={"pregunta": "¿Estás seguro?"})

        assert response.status_code == 200
        data = response.json()
        assert data["pregunta"] == "¿Estás seguro?"

    @pytest.mark.asyncio
    async def test_responder_interrupt(
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test POST /features/{fid}/hitl/responder retorna 200 OK."""
        answered = {
            **sample_interrupt,
            "estado": EstadoInterruptHITL.RESPONDIDO,
            "respuesta": {"texto": "Sí", "rol": "PO"},
        }
        mock_interrupt_service.get = AsyncMock(return_value=sample_interrupt)
        mock_interrupt_service.responder = AsyncMock(return_value=answered)
        fid = sample_interrupt["feature_id"]

        response = await client.post(
            f"/features/{fid}/hitl/responder",
            json={
                "interrupt_id": sample_interrupt["id"],
                "respuesta": "Sí",
                "rol": "PO",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == EstadoInterruptHITL.RESPONDIDO.value

    @pytest.mark.asyncio
    async def test_responder_interrupt_404(
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test POST /features/{fid}/hitl/responder retorna 404 cuando no existe."""
        mock_interrupt_service.get = AsyncMock(return_value=None)
        fid = str(uuid.uuid4())

        response = await client.post(
            f"/features/{fid}/hitl/responder",
            json={
                "interrupt_id": str(uuid.uuid4()),
                "respuesta": "Sí",
                "rol": "PO",
            },
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_procesar_interrupt(
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test PATCH /interrupts/{id}/procesar retorna 200 OK."""
        processed = {**sample_interrupt, "estado": EstadoInterruptHITL.PROCESADO}
        mock_interrupt_service.get = AsyncMock(return_value=sample_interrupt)
        mock_interrupt_service.marcar_procesado = AsyncMock(return_value=processed)
        iid = sample_interrupt["id"]

        response = await client.patch(
            f"/interrupts/{iid}/procesar",
            headers={"X-Service-Token": "test-service-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == EstadoInterruptHITL.PROCESADO.value

    @pytest.mark.asyncio
    async def test_procesar_interrupt_409(
        self, client: AsyncClient, mock_interrupt_service: MagicMock, sample_interrupt: dict
    ):
        """Test PATCH /interrupts/{id}/procesar retorna 409 si ya fue procesado."""
        processed = {**sample_interrupt, "estado": EstadoInterruptHITL.PROCESADO}
        mock_interrupt_service.get = AsyncMock(return_value=processed)
        iid = sample_interrupt["id"]

        response = await client.patch(
            f"/interrupts/{iid}/procesar",
            headers={"X-Service-Token": "test-service-token"},
        )

        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_eliminar_204(self, client: AsyncClient, mock_interrupt_service: MagicMock):
        """Test DELETE /interrupts/{id} retorna 204 NO CONTENT."""
        mock_interrupt_service.delete = AsyncMock(return_value=True)
        iid = str(uuid.uuid4())

        response = await client.delete(f"/interrupts/{iid}")

        assert response.status_code == 204