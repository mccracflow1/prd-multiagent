"""Pytest configuration shared por tests de routers."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.api.app import create_app
from backend.models.domain import Feature, EstadoFlujoFeature, TipoArtefacto


@pytest.fixture
def mock_feature() -> Feature:
    """Feature mock con atributos básicos."""
    feature = MagicMock(spec=Feature)
    feature.id = uuid.uuid4()
    feature.proyecto_id = uuid.uuid4()
    feature.lt_responsable_id = uuid.uuid4()
    feature.titulo_idea = "Feature Test"
    feature.descripcion_idea = "Descripción test"
    feature.estado_flujo_feature = EstadoFlujoFeature.BORRADOR
    feature.gi_artefacto_id = None
    feature.repo_url = None
    feature.feature_padre_id = None
    feature.creado_en = None
    feature.actualizado_en = None
    return feature


@pytest.fixture
def mock_graph_launcher() -> MagicMock:
    """Mock del GraphLauncherService."""
    launcher = MagicMock()
    launcher.lanzar_grafo_0 = AsyncMock()
    launcher.lanzar_grafo_1 = AsyncMock()
    launcher.lanzar_grafo_2 = AsyncMock()
    launcher.lanzar_grafo_3 = AsyncMock()
    launcher.lanzar_grafo_4 = AsyncMock(return_value=str(uuid.uuid4()))
    return launcher


@pytest_asyncio.fixture
async def client(mock_graph_launcher: MagicMock) -> AsyncClient:
    """Crea un AsyncClient para tests de integración."""
    app = create_app()

    async def override_get_graph_launcher():
        return mock_graph_launcher

    app.dependency_overrides[
        "backend.services.graph_launcher.get_graph_launcher"
    ] = override_get_graph_launcher

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
