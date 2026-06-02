"""Tests de integración para features router."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.api.app import create_app
from backend.models.domain import Feature, EstadoFlujoFeature
from backend.schemas.domain import FeatureCreate, FeatureEstadoUpdate, FeatureAprobacionGI, DSRChecklist


def _mock_feature(estado: EstadoFlujoFeature = EstadoFlujoFeature.BORRADOR, **kwargs) -> MagicMock:
    feature = MagicMock(spec=Feature)
    feature.id = uuid.uuid4()
    feature.proyecto_id = uuid.uuid4()
    feature.lt_responsable_id = uuid.uuid4()
    feature.titulo_idea = "Feature Test"
    feature.descripcion_idea = "Descripción test"
    feature.estado_flujo_feature = estado
    feature.gi_artefacto_id = kwargs.get("gi_artefacto_id", None)
    feature.repo_url = kwargs.get("repo_url", None)
    feature.feature_padre_id = None
    feature.creado_en = None
    feature.actualizado_en = None
    for k, v in kwargs.items():
        setattr(feature, k, v)
    return feature


class TestFeaturesCrud:

    @pytest.mark.asyncio
    async def test_crear_feature_201(self, client: AsyncClient) -> None:
        """POST /features/ crea feature y retorna 201."""
        feature_id = uuid.uuid4()
        created = _mock_feature(EstadoFlujoFeature.BORRADOR, id=feature_id)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.create = AsyncMock(return_value=created)

            response = await client.post(
                "/features/",
                json={
                    "proyecto_id": str(uuid.uuid4()),
                    "titulo_idea": "Test",
                    "descripcion_idea": "Test desc",
                },
            )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == str(feature_id)

    @pytest.mark.asyncio
    async def test_crear_feature_422(self, client: AsyncClient) -> None:
        """POST /features/ con datos inválidos retorna 422."""
        response = await client.post("/features/", json={"proyecto_id": "not-a-uuid"})
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_listar_features_200(self, client: AsyncClient) -> None:
        """GET /features/ retorna lista de features."""
        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.list = AsyncMock(return_value=[_mock_feature(), _mock_feature()])

            response = await client.get("/features/")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2

    @pytest.mark.asyncio
    async def test_listar_features_con_proyecto_id(self, client: AsyncClient) -> None:
        """GET /features/?proyecto_id= filtra por proyecto."""
        proyecto_id = uuid.uuid4()

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.listar_por_proyecto = AsyncMock(return_value=[_mock_feature()])

            response = await client.get(f"/features/?proyecto_id={proyecto_id}")

        assert response.status_code == 200
        mock_svc.listar_por_proyecto.assert_called_once()

    @pytest.mark.asyncio
    async def test_obtener_feature_200(self, client: AsyncClient) -> None:
        """GET /features/{fid} retorna feature cuando existe."""
        feature = _mock_feature()

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.get(f"/features/{feature.id}")

        assert response.status_code == 200
        assert response.json()["id"] == str(feature.id)

    @pytest.mark.asyncio
    async def test_obtener_feature_404(self, client: AsyncClient) -> None:
        """GET /features/{fid} retorna 404 cuando no existe."""
        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=None)

            response = await client.get(f"/features/{uuid.uuid4()}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_actualizar_feature_200(self, client: AsyncClient) -> None:
        """PUT /features/{fid} actualiza y retorna feature."""
        feature = _mock_feature(titulo_idea="Old")
        updated = _mock_feature(titulo_idea="New")

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.update = AsyncMock(return_value=updated)

            response = await client.put(
                f"/features/{feature.id}",
                json={"titulo_idea": "New"},
            )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_actualizar_feature_404(self, client: AsyncClient) -> None:
        """PUT /features/{fid} retorna 404 cuando no existe."""
        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.update = AsyncMock(return_value=None)

            response = await client.put(
                f"/features/{uuid.uuid4()}",
                json={"titulo_idea": "New"},
            )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_eliminar_feature_204(self, client: AsyncClient) -> None:
        """DELETE /features/{fid} elimina y retorna 204."""
        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.delete = AsyncMock(return_value=True)

            response = await client.delete(f"/features/{uuid.uuid4()}")

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_eliminar_feature_404(self, client: AsyncClient) -> None:
        """DELETE /features/{fid} retorna 404 cuando no existe."""
        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.delete = AsyncMock(return_value=False)

            response = await client.delete(f"/features/{uuid.uuid4()}")

        assert response.status_code == 404


class TestTransicionEstado:

    @pytest.mark.asyncio
    async def test_transicionar_estado_exito(self, client: AsyncClient) -> None:
        """PATCH /features/{fid}/estado transiciona correctamente."""
        feature = _mock_feature(EstadoFlujoFeature.DIAGNOSTICANDO)
        transitioned = _mock_feature(EstadoFlujoFeature.ELICITANDO)

        with patch("backend.api.routers.features.feature_service") as mock_svc, \
             patch("backend.api.routers.features._cerrar_sesion_si_elic_completada") as mock_cerrar:
            mock_svc.get = AsyncMock(return_value=feature)
            mock_svc.transicionar = AsyncMock(return_value=transitioned)
            mock_svc.cerrar_sesion_activa = AsyncMock()

            response = await client.patch(
                f"/features/{feature.id}/estado",
                json={"estado_flujo_feature": "ELICITANDO"},
            )

        assert response.status_code == 200
        assert response.json()["estado_flujo_feature"] == "ELICITANDO"

    @pytest.mark.asyncio
    async def test_transicionar_estado_transicion_invalida(self, client: AsyncClient) -> None:
        """Transición inválida retorna 422."""
        feature = _mock_feature(EstadoFlujoFeature.BORRADOR)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)
            mock_svc.transicionar = AsyncMock(side_effect=ValueError("Transición inválida"))

            response = await client.patch(
                f"/features/{feature.id}/estado",
                json={"estado_flujo_feature": "HU_APROBADAS"},
            )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_transicionar_estado_feature_no_encontrada(self, client: AsyncClient) -> None:
        """Feature no encontrada retorna 404."""
        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=None)

            response = await client.patch(
                f"/features/{uuid.uuid4()}/estado",
                json={"estado_flujo_feature": "ELICITANDO"},
            )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_transicionar_estado_req_tec_prohibido(self, client: AsyncClient) -> None:
        """REQ_TECNICOS_APROBADOS requiere aprobar-gi retorna 400."""
        feature = _mock_feature(EstadoFlujoFeature.GI_FINAL_PENDIENTE)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.patch(
                f"/features/{feature.id}/estado",
                json={"estado_flujo_feature": "REQ_TECNICOS_APROBADOS"},
            )

        assert response.status_code == 400


class TestAprobarGi:

    @pytest.mark.asyncio
    async def test_aprobar_gi_exito(self, client: AsyncClient) -> None:
        """aprobar-gi con DSR completo transiciona a REQ_TECNICOS_APROBADOS."""
        feature = _mock_feature(EstadoFlujoFeature.GI_FINAL_PENDIENTE)
        transitioned = _mock_feature(EstadoFlujoFeature.REQ_TECNICOS_APROBADOS)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.transicionar = AsyncMock(return_value=transitioned)

            response = await client.patch(
                f"/features/{feature.id}/aprobar-gi",
                json={
                    "estado_flujo_feature": "REQ_TECNICOS_APROBADOS",
                    "dsr_checklist": {
                        "gi_final_con_nfrs_numericos": True,
                        "adrs_con_tradeoffs": True,
                        "componentes_con_responsabilidades": True,
                        "sin_tbds_sin_responsable": True,
                        "sesion_elicitacion_cerrada": True,
                        "sub_critico_grafo2_aprobo": True,
                    },
                },
            )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_aprobar_gi_dsr_incompleto(self, client: AsyncClient) -> None:
        """aprobar-gi con DSR incompleto retorna 422."""
        feature = _mock_feature(EstadoFlujoFeature.GI_FINAL_PENDIENTE)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.patch(
                f"/features/{feature.id}/aprobar-gi",
                json={
                    "estado_flujo_feature": "REQ_TECNICOS_APROBADOS",
                    "dsr_checklist": {
                        "gi_final_con_nfrs_numericos": False,
                        "adrs_con_tradeoffs": True,
                        "componentes_con_responsabilidades": True,
                        "sin_tbds_sin_responsable": True,
                        "sesion_elicitacion_cerrada": True,
                        "sub_critico_grafo2_aprobo": True,
                    },
                },
            )

        assert response.status_code == 422
        data = response.json()
        assert "DSR_INCOMPLETO" in str(data)

    @pytest.mark.asyncio
    async def test_aprobar_gi_estado_erroneo(self, client: AsyncClient) -> None:
        """aprobar-gi con estado incorrecto retorna 400."""
        feature = _mock_feature(EstadoFlujoFeature.BORRADOR)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.patch(
                f"/features/{feature.id}/aprobar-gi",
                json={
                    "estado_flujo_feature": "REQ_TECNICOS_APROBADOS",
                    "dsr_checklist": {
                        "gi_final_con_nfrs_numericos": True,
                        "adrs_con_tradeoffs": True,
                        "componentes_con_responsabilidades": True,
                        "sin_tbds_sin_responsable": True,
                        "sesion_elicitacion_cerrada": True,
                        "sub_critico_grafo2_aprobo": True,
                    },
                },
            )

        assert response.status_code == 400


class TestDiagnosticoResumen:

    @pytest.mark.asyncio
    async def test_get_diagnostico(self, client: AsyncClient) -> None:
        """GET /features/{fid}/diagnostico retorna diagnostico y comprension."""
        feature = _mock_feature()

        with patch("backend.api.routers.features.feature_service") as mock_svc, \
             patch("backend.api.routers.features.artefacto_service") as mock_art:
            mock_svc.get = AsyncMock(return_value=feature)
            mock_art.get_ultimo_por_tipo = AsyncMock(return_value=None)

            response = await client.get(f"/features/{feature.id}/diagnostico")

        assert response.status_code == 200
        data = response.json()
        assert "diagnostico" in data
        assert "comprension" in data

    @pytest.mark.asyncio
    async def test_get_resumen(self, client: AsyncClient) -> None:
        """GET /features/{fid}/resumen retorna FeatureResumen agregado."""
        feature = _mock_feature()

        with patch("backend.api.routers.features.feature_service") as mock_svc, \
             patch("backend.api.routers.features.artefacto_service") as mock_art, \
             patch("backend.api.routers.features.componente_service") as mock_comp, \
             patch("backend.api.routers.features.adr_service") as mock_adr, \
             patch("backend.api.routers.features.nfr_service") as mock_nfr, \
             patch("backend.api.routers.features.plan_service") as mock_plan:
            mock_svc.get = AsyncMock(return_value=feature)
            mock_art.get_ultimo_por_tipo = AsyncMock(return_value=None)
            mock_comp.listar_por_feature = AsyncMock(return_value=[])
            mock_adr.listar_por_feature = AsyncMock(return_value=[])
            mock_nfr.listar_por_feature = AsyncMock(return_value=[])
            mock_plan.get_por_feature = AsyncMock(return_value=None)

            response = await client.get(f"/features/{feature.id}/resumen")

        assert response.status_code == 200
        data = response.json()
        assert "feature" in data
        assert "gi_final" in data


class TestRelanzarDiagnostico:

    @pytest.mark.asyncio
    async def test_relanzar_diagnostico_422_estado_invalido(self, client: AsyncClient) -> None:
        """relanzar-diagnostico solo permite estado DIAGNOSTICANDO."""
        feature = _mock_feature(EstadoFlujoFeature.BORRADOR)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.post(f"/features/{feature.id}/relanzar-diagnostico")

        assert response.status_code == 422


class TestIniciarDefinicionTecnica:

    @pytest.mark.asyncio
    async def test_iniciar_definicion_tecnica(self, client: AsyncClient) -> None:
        """iniciar-definicion-tecnica acepta GI_BORRADOR o DEFINIENDO_REQ_TECNICOS."""
        feature = _mock_feature(EstadoFlujoFeature.GI_BORRADOR)
        transitioned = _mock_feature(EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)
            mock_svc.transicionar = AsyncMock(return_value=transitioned)

            response = await client.post(f"/features/{feature.id}/iniciar-definicion-tecnica")

        assert response.status_code == 200


class TestIniciarGeneracionHu:

    @pytest.mark.asyncio
    async def test_iniciar_generacion_hu_estado_invalido(self, client: AsyncClient) -> None:
        """iniciar-generacion-hu requiere REQ_TECNICOS_APROBADOS."""
        feature = _mock_feature(EstadoFlujoFeature.BORRADOR)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.post(f"/features/{feature.id}/iniciar-generacion-hu")

        assert response.status_code == 422


class TestIniciarGeneracionPrd:

    @pytest.mark.asyncio
    async def test_iniciar_generacion_prd_exito(self, client: AsyncClient) -> None:
        """iniciar-generacion-prd con HU_APROBADAS funciona correctamente."""
        feature = _mock_feature(EstadoFlujoFeature.HU_APROBADAS)
        prd_id = str(uuid.uuid4())

        with patch("backend.api.routers.features.feature_service") as mock_svc, \
             patch("backend.api.routers.features.launcher") as mock_launcher:
            mock_svc.get = AsyncMock(return_value=feature)
            mock_svc.transicionar = AsyncMock(return_value=feature)
            mock_launcher.lanzar_grafo_4 = AsyncMock(return_value=prd_id)

            response = await client.post(
                f"/features/{feature.id}/iniciar-generacion-prd",
                json={"hu_ids": [str(uuid.uuid4()), str(uuid.uuid4())]},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "LANZADO"
        assert data["prd_id"] == prd_id

    @pytest.mark.asyncio
    async def test_iniciar_generacion_prd_estado_invalido(self, client: AsyncClient) -> None:
        """iniciar-generacion-prd con estado incorrecto retorna 422."""
        feature = _mock_feature(EstadoFlujoFeature.BORRADOR)

        with patch("backend.api.routers.features.feature_service") as mock_svc:
            mock_svc.get = AsyncMock(return_value=feature)

            response = await client.post(
                f"/features/{feature.id}/iniciar-generacion-prd",
                json={"hu_ids": [str(uuid.uuid4())]},
            )

        assert response.status_code == 422
