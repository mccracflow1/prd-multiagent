"""Tests de integración para internal router."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.api.app import create_app
from backend.models.domain import Feature, EstadoFlujoFeature
from backend.schemas.domain import FeatureEstadoInternoUpdate


def _mock_feature(estado: EstadoFlujoFeature = EstadoFlujoFeature.BORRADOR, **kwargs) -> MagicMock:
    feature = MagicMock(spec=Feature)
    feature.id = uuid.uuid4()
    feature.proyecto_id = uuid.uuid4()
    feature.lt_responsable_id = uuid.uuid4()
    feature.titulo_idea = "Feature Test"
    feature.descripcion_idea = "Descripción test"
    feature.estado_flujo_feature = estado
    feature.gi_artefacto_id = None
    feature.repo_url = None
    feature.feature_padre_id = None
    feature.creado_en = None
    feature.actualizado_en = None
    for k, v in kwargs.items():
        setattr(feature, k, v)
    return feature


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """Crea un AsyncClient para tests de integración de internal."""
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


SERVICE_TOKEN = "changeme-internal-service-token"
HEADERS = {"X-Service-Token": SERVICE_TOKEN}


class TestSenalEstado:

    @pytest.mark.asyncio
    async def test_senal_estado_elicitando_crea_sesion(self, client: AsyncClient) -> None:
        """POST /internal/features/{fid}/estado con ELICITANDO crea sesión y lanza grafo 1."""
        feature = _mock_feature(EstadoFlujoFeature.ELICITANDO)

        with patch("backend.api.routers.internal.feature_service") as mock_feat, \
             patch("backend.api.routers.internal.sesion_service") as mock_sesion, \
             patch("backend.api.routers.internal.launcher") as mock_launcher:
            mock_feat.get = AsyncMock(return_value=feature)
            mock_feat.transicionar = AsyncMock(return_value=feature)
            mock_sesion.create = AsyncMock()

            response = await client.post(
                f"/internal/features/{feature.id}/estado",
                headers=HEADERS,
                json={"estado_flujo_feature": "ELICITANDO"},
            )

        assert response.status_code == 200
        mock_sesion.create.assert_called_once()
        mock_launcher.lanzar_grafo_1.assert_called_once()

    @pytest.mark.asyncio
    async def test_senal_estado_definiendo_req_lanza_grafo_2(self, client: AsyncClient) -> None:
        """POST /internal/features/{fid}/estado con DEFINIENDO_REQ_TECNICOS lanza grafo 2."""
        feature = _mock_feature(EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS)

        with patch("backend.api.routers.internal.feature_service") as mock_feat, \
             patch("backend.api.routers.internal.launcher") as mock_launcher:
            mock_feat.get = AsyncMock(return_value=feature)
            mock_feat.transicionar = AsyncMock(return_value=feature)

            response = await client.post(
                f"/internal/features/{feature.id}/estado",
                headers=HEADERS,
                json={"estado_flujo_feature": "DEFINIENDO_REQ_TECNICOS"},
            )

        assert response.status_code == 200
        mock_launcher.lanzar_grafo_2.assert_called_once()

    @pytest.mark.asyncio
    async def test_senal_estado_no_permitido(self, client: AsyncClient) -> None:
        """Estado no en ESTADOS_INTERNOS_PERMITIDOS retorna 403."""
        feature = _mock_feature(EstadoFlujoFeature.BORRADOR)

        with patch("backend.api.routers.internal.feature_service") as mock_feat:
            mock_feat.get = AsyncMock(return_value=feature)

            response = await client.post(
                f"/internal/features/{feature.id}/estado",
                headers=HEADERS,
                json={"estado_flujo_feature": "HU_APROBADAS"},
            )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_senal_estado_feature_no_encontrada(self, client: AsyncClient) -> None:
        """Feature no encontrada retorna 404."""
        with patch("backend.api.routers.internal.feature_service") as mock_feat:
            mock_feat.get = AsyncMock(return_value=None)

            response = await client.post(
                f"/internal/features/{uuid.uuid4()}/estado",
                headers=HEADERS,
                json={"estado_flujo_feature": "ELICITANDO"},
            )

        assert response.status_code == 404


class TestActualizarIdea:

    @pytest.mark.asyncio
    async def test_actualizar_idea_interna(self, client: AsyncClient) -> None:
        """PATCH /internal/features/{fid}/idea actualiza titulo y descripcion."""
        feature = _mock_feature(EstadoFlujoFeature.DIAGNOSTICANDO)
        updated = _mock_feature(
            EstadoFlujoFeature.DIAGNOSTICANDO,
            titulo_idea="Título enriquecido",
            descripcion_idea="Descripción enriquecida",
        )

        with patch("backend.api.routers.internal.feature_service") as mock_feat:
            mock_feat.get = AsyncMock(return_value=feature)
            mock_feat.update = AsyncMock(return_value=updated)

            response = await client.patch(
                f"/internal/features/{feature.id}/idea",
                headers=HEADERS,
                json={
                    "titulo_idea": "Título enriquecido",
                    "descripcion_idea": "Descripción enriquecida",
                },
            )

        assert response.status_code == 200


class TestPrdAprobado:

    @pytest.mark.asyncio
    async def test_prd_aprobado_exito(self, client: AsyncClient) -> None:
        """PRD existente y que pertenece a feature retorna 200."""
        feature = _mock_feature(EstadoFlujoFeature.GENERANDO_PRD)
        prd_id = uuid.uuid4()

        mock_prd = MagicMock()
        mock_prd.id = prd_id
        mock_prd.feature_id = feature.id

        with patch("backend.api.routers.internal.prd_service") as mock_prd_svc:
            mock_prd_svc.get = AsyncMock(return_value=mock_prd)

            response = await client.patch(
                f"/internal/features/{feature.id}/prd-aprobado",
                headers=HEADERS,
                json={"prd_id": str(prd_id)},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["ok"] is True

    @pytest.mark.asyncio
    async def test_prd_aprobado_no_encontrado(self, client: AsyncClient) -> None:
        """PRD no encontrado retorna 404."""
        feature = _mock_feature(EstadoFlujoFeature.GENERANDO_PRD)

        with patch("backend.api.routers.internal.prd_service") as mock_prd_svc:
            mock_prd_svc.get = AsyncMock(return_value=None)

            response = await client.patch(
                f"/internal/features/{feature.id}/prd-aprobado",
                headers=HEADERS,
                json={"prd_id": str(uuid.uuid4())},
            )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_prd_aprobado_feature_mismatch(self, client: AsyncClient) -> None:
        """PRD que no pertenece a la feature retorna 422."""
        feature = _mock_feature(EstadoFlujoFeature.GENERANDO_PRD)
        prd_id = uuid.uuid4()

        mock_prd = MagicMock()
        mock_prd.id = prd_id
        mock_prd.feature_id = uuid.uuid4()

        with patch("backend.api.routers.internal.prd_service") as mock_prd_svc:
            mock_prd_svc.get = AsyncMock(return_value=mock_prd)

            response = await client.patch(
                f"/internal/features/{feature.id}/prd-aprobado",
                headers=HEADERS,
                json={"prd_id": str(prd_id)},
            )

        assert response.status_code == 422


class TestSinServiceToken:

    @pytest.mark.asyncio
    async def test_sin_service_token(self, client: AsyncClient) -> None:
        """Sin X-Service-Token retorna 422 (validation error)."""
        response = await client.post(
            f"/internal/features/{uuid.uuid4()}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
        )
        assert response.status_code == 422
