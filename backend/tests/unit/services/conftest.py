"""Pytest configuration shared por todos los tests de servicios."""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.domain import Feature, ADR, EstadoFlujoFeature, EstadoADR


@pytest.fixture
def mock_db() -> AsyncSession:
    """Crea un AsyncSession mock para usar en tests de servicios."""
    db = MagicMock(spec=AsyncSession)
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    db.add = MagicMock()
    return db


@pytest.fixture
def mock_feature() -> Feature:
    """Feature mock con atributos básicos."""
    feature = MagicMock(spec=Feature)
    feature.id = uuid.uuid4()
    feature.proyecto_id = uuid.uuid4()
    feature.estado_flujo_feature = EstadoFlujoFeature.BORRADOR
    feature.titulo = "Feature Test"
    return feature


@pytest.fixture
def mock_adr() -> ADR:
    """ADR mock con atributos básicos."""
    adr = MagicMock(spec=ADR)
    adr.id = uuid.uuid4()
    adr.feature_id = uuid.uuid4()
    adr.proyecto_id = uuid.uuid4()
    adr.titulo = "ADR Test"
    adr.alcance = "GLOBAL"
    adr.estado = EstadoADR.BORRADOR
    return adr