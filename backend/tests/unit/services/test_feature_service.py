"""Tests unitarios para FeatureService."""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.domain import (
    Feature,
    EstadoFlujoFeature,
    SesionElicitacion,
    EstadoSesion,
)
from backend.services.feature import FeatureService, FeatureStateMachine, TRANSICIONES_VALIDAS


class TestFeatureServiceTransiciones:
    def test_es_transicion_valida_valida(self) -> None:
        """Verifica transiciones válidas conocidas."""
        service = FeatureService()
        assert service.es_transicion_valida(
            EstadoFlujoFeature.BORRADOR, EstadoFlujoFeature.DIAGNOSTICANDO
        ) is True

    def test_es_transicion_valida_invalida(self) -> None:
        """Rechaza transiciones no definidas."""
        service = FeatureService()
        assert service.es_transicion_valida(
            EstadoFlujoFeature.BORRADOR, EstadoFlujoFeature.HU_APROBADAS
        ) is False

    def test_es_transicion_valida_estado_terminal(self) -> None:
        """Un estado terminal no tiene transiciones válidas."""
        service = FeatureService()
        assert (
            service.es_transicion_valida(
                EstadoFlujoFeature.LISTA_PARA_DESARROLLO, EstadoFlujoFeature.BORRADOR
            )
            is False
        )

    def test_es_estado_terminal_verdadero(self) -> None:
        """es_estado_terminal retorna True para estados sin transiciones salientes."""
        sm = FeatureStateMachine()
        assert sm.es_estado_terminal(EstadoFlujoFeature.LISTA_PARA_DESARROLLO) is True

    def test_es_estado_terminal_falso(self) -> None:
        """es_estado_terminal retorna False para estados con transiciones salientes."""
        sm = FeatureStateMachine()
        assert sm.es_estado_terminal(EstadoFlujoFeature.BORRADOR) is False


class TestFeatureServiceTransicionar:
    @pytest.mark.asyncio
    async def test_transicionar_exito(self, mock_db: AsyncSession) -> None:
        """transicionar cambia el estado y retorna el feature actualizado."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        mock_feature = MagicMock(spec=Feature)
        mock_feature.id = feature_id
        mock_feature.estado_flujo_feature = EstadoFlujoFeature.BORRADOR

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_feature

        async def fake_execute(query):
            return mock_result

        mock_db.execute = fake_execute

        result = await service.transicionar(
            mock_db,
            id=feature_id,
            nuevo_estado=EstadoFlujoFeature.DIAGNOSTICANDO,
        )

        assert result is mock_feature
        assert mock_feature.estado_flujo_feature == EstadoFlujoFeature.DIAGNOSTICANDO
        mock_db.flush.assert_called()
        mock_db.refresh.assert_called()

    @pytest.mark.asyncio
    async def test_transicionar_feature_none(self, mock_db: AsyncSession) -> None:
        """transicionar retorna None cuando el feature no existe."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None

        async def fake_execute(query):
            return mock_result

        mock_db.execute = fake_execute

        result = await service.transicionar(
            mock_db,
            id=feature_id,
            nuevo_estado=EstadoFlujoFeature.DIAGNOSTICANDO,
        )

        assert result is None

    @pytest.mark.asyncio
    async def test_transicionar_transicion_invalida(self, mock_db: AsyncSession) -> None:
        """transicionar lanza ValueError cuando la transición es inválida."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        mock_feature = MagicMock(spec=Feature)
        mock_feature.id = feature_id
        mock_feature.estado_flujo_feature = EstadoFlujoFeature.BORRADOR

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_feature

        async def fake_execute(query):
            return mock_result

        mock_db.execute = fake_execute

        with pytest.raises(ValueError, match="Transición inválida"):
            await service.transicionar(
                mock_db,
                id=feature_id,
                nuevo_estado=EstadoFlujoFeature.LISTA_PARA_DESARROLLO,
            )

    @pytest.mark.asyncio
    async def test_transicionar_con_extra(self, mock_db: AsyncSession) -> None:
        """transicionar aplica campos extra además del estado."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        mock_feature = MagicMock(spec=Feature)
        mock_feature.id = feature_id
        mock_feature.estado_flujo_feature = EstadoFlujoFeature.BORRADOR
        mock_feature.titulo = "old"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_feature

        async def fake_execute(query):
            return mock_result

        mock_db.execute = fake_execute

        await service.transicionar(
            mock_db,
            id=feature_id,
            nuevo_estado=EstadoFlujoFeature.DIAGNOSTICANDO,
            extra={"titulo": "new"},
        )

        assert mock_feature.titulo == "new"


class TestFeatureServiceCerrarSesionActiva:
    @pytest.mark.asyncio
    async def test_cerrar_sesion_activa_con_sesion(self, mock_db: AsyncSession) -> None:
        """cerrar_sesion_activa actualiza estado a CERRADA cuando hay sesión activa."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        mock_sesion = MagicMock(spec=SesionElicitacion)
        mock_sesion.id = uuid.uuid4()
        mock_sesion.estado = EstadoSesion.ACTIVA

        mock_feature = MagicMock(spec=Feature)
        mock_feature.id = feature_id
        mock_feature.estado_flujo_feature = EstadoFlujoFeature.ELICITANDO

        call_count = 0

        async def fake_execute(query):
            nonlocal call_count
            call_count += 1
            mock_result = MagicMock()
            if call_count == 1:
                mock_result.scalar_one_or_none.return_value = mock_feature
            else:
                mock_result.scalar_one_or_none.return_value = mock_sesion
            return mock_result

        mock_db.execute = fake_execute

        result = await service.cerrar_sesion_activa(mock_db, feature_id=feature_id)

        assert result is mock_feature
        assert mock_sesion.estado == EstadoSesion.CERRADA
        mock_db.flush.assert_called()

    @pytest.mark.asyncio
    async def test_cerrar_sesion_activa_sin_sesion(self, mock_db: AsyncSession) -> None:
        """cerrar_sesion_activa no hace nada cuando no hay sesión activa."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        mock_feature = MagicMock(spec=Feature)
        mock_feature.id = feature_id
        mock_feature.estado_flujo_feature = EstadoFlujoFeature.ELICITANDO

        call_count = 0

        async def fake_execute(query):
            nonlocal call_count
            call_count += 1
            mock_result = MagicMock()
            if call_count == 1:
                mock_result.scalar_one_or_none.return_value = mock_feature
            else:
                mock_result.scalar_one_or_none.return_value = None
            return mock_result

        mock_db.execute = fake_execute

        result = await service.cerrar_sesion_activa(mock_db, feature_id=feature_id)

        assert result is mock_feature

    @pytest.mark.asyncio
    async def test_cerrar_sesion_activa_feature_none(self, mock_db: AsyncSession) -> None:
        """cerrar_sesion_activa retorna None cuando el feature no existe."""
        service = FeatureService()
        feature_id = uuid.uuid4()

        async def fake_execute(query):
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            return mock_result

        mock_db.execute = fake_execute

        result = await service.cerrar_sesion_activa(mock_db, feature_id=feature_id)

        assert result is None


class TestFeatureServiceListarPorProyecto:
    @pytest.mark.asyncio
    async def test_listar_por_proyecto(self, mock_db: AsyncSession) -> None:
        """listar_por_proyecto retorna features del proyecto."""
        service = FeatureService()
        proyecto_id = uuid.uuid4()
        mock_features = [MagicMock(), MagicMock()]

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_features
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute.return_value = mock_result

        result = await service.listar_por_proyecto(mock_db, proyecto_id=proyecto_id)

        assert result == mock_features
        mock_db.execute.assert_called_once()