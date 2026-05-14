"""Tests unitarios para CRUDBase — usa modelos SQLAlchemy reales con AsyncSession mock."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.services.base import CRUDBase
from backend.models.domain import ADR, Feature, Proyecto, Usuario


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _make_db() -> AsyncSession:
    """Crea un AsyncSession mock para usar en tests."""
    db = MagicMock(spec=AsyncSession)
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    db.add = MagicMock()
    return db


def _scalar_result(value):
    """Crea un resultado mock con scalar_one_or_none() retornando value."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = value
    return mock_result


def _scalars_result(items: list):
    """Crea un resultado mock para .scalars().all()."""
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = items
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    return mock_result


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseInit
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseInit:
    def test_init_with_model_argument(self) -> None:
        """Se puede instanciar pasando el modelo directamente."""
        crud = CRUDBase(ADR)
        assert crud.model is ADR

    def test_init_without_model_auto_detects(self) -> None:
        """Si se omite el modelo, se auto-detecta desde el TypeVar."""
        class MyService(CRUDBase[ADR]):
            pass

        crud = MyService()
        assert crud.model is ADR

    def test_init_without_model_raises_on_access(self) -> None:
        """CRUDBase sin TypeVar concreto lanza AttributeError al acceder a .model."""
        crud = CRUDBase()
        with pytest.raises(AttributeError):
            _ = crud.model  # triggers lazy detection which fails

    def test_model_property_cached(self) -> None:
        """Segunda llamada a .model retorna el mismo objeto (cached)."""
        class MyService(CRUDBase[Feature]):
            pass

        svc = MyService()
        assert svc.model is Feature
        assert svc.model is Feature  # segunda llamada, sigue siendo Feature


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseGet
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseGet:
    @pytest.mark.asyncio
    async def test_get_found(self) -> None:
        """get retorna la instancia cuando el registro existe."""
        db = _make_db()
        crud = CRUDBase(ADR)
        expected_id = uuid.uuid4()
        mock_instance = MagicMock(spec=ADR)
        mock_instance.id = expected_id

        db.execute.return_value = _scalar_result(mock_instance)

        result = await crud.get(db, expected_id)

        assert result is mock_instance
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_not_found(self) -> None:
        """get retorna None cuando el registro no existe."""
        db = _make_db()
        crud = CRUDBase(ADR)
        db.execute.return_value = _scalar_result(None)

        result = await crud.get(db, uuid.uuid4())

        assert result is None


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseList
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseList:
    @pytest.mark.asyncio
    async def test_list_no_filters(self) -> None:
        """list retorna todos los registros sin filtros."""
        db = _make_db()
        crud = CRUDBase(ADR)
        mock_instances = [MagicMock(spec=ADR), MagicMock(spec=ADR)]
        db.execute.return_value = _scalars_result(mock_instances)

        result = await crud.list(db)

        assert result == mock_instances
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_with_filter_feature_id(self) -> None:
        """list aplica los filtros correctamente y devuelve resultados."""
        db = _make_db()
        crud = CRUDBase(ADR)
        feature_id = uuid.uuid4()
        mock_adr = MagicMock(spec=ADR)
        mock_adr.feature_id = feature_id
        db.execute.return_value = _scalars_result([mock_adr])

        result = await crud.list(db, feature_id=feature_id)

        assert len(result) == 1
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_with_skip_limit(self) -> None:
        """list respeta skip/limit y devuelve la lista correcta."""
        db = _make_db()
        crud = CRUDBase(ADR)
        db.execute.return_value = _scalars_result([])

        result = await crud.list(db, skip=10, limit=5)

        assert result == []
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_unknown_filter_ignored(self) -> None:
        """list ignora filtros cuyo atributo no existe en el modelo."""
        db = _make_db()
        crud = CRUDBase(ADR)
        db.execute.return_value = _scalars_result([])

        # campo_inexistente no existe en ADR → se ignora
        result = await crud.list(db, campo_inexistente="foo")

        assert result == []

    @pytest.mark.asyncio
    async def test_list_none_filter_ignored(self) -> None:
        """list ignora filtros con valor None."""
        db = _make_db()
        crud = CRUDBase(ADR)
        db.execute.return_value = _scalars_result([])

        result = await crud.list(db, feature_id=None)

        assert result == []


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseCreate
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseCreate:
    @pytest.mark.asyncio
    async def test_create_calls_add_flush_refresh(self) -> None:
        """create llama add, flush y refresh y retorna el objeto."""
        db = _make_db()
        crud = CRUDBase(Proyecto)
        obj_in = {
            "nombre": "Test Proyecto",
            "propietario_id": uuid.uuid4(),
        }

        result = await crud.create(db, obj_in=obj_in)

        db.add.assert_called_once()
        db.flush.assert_called_once()
        db.refresh.assert_called_once()
        assert result is not None

    @pytest.mark.asyncio
    async def test_create_returns_model_instance(self) -> None:
        """create retorna una instancia del modelo."""
        db = _make_db()
        crud = CRUDBase(Proyecto)
        obj_in = {"nombre": "Proj", "propietario_id": uuid.uuid4()}

        result = await crud.create(db, obj_in=obj_in)

        assert isinstance(result, Proyecto)


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseUpdate
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseUpdate:
    @pytest.mark.asyncio
    async def test_update_found(self) -> None:
        """update aplica setattr a cada campo y retorna el objeto actualizado."""
        db = _make_db()
        crud = CRUDBase(Proyecto)
        expected_id = uuid.uuid4()
        mock_instance = MagicMock(spec=Proyecto)
        mock_instance.id = expected_id
        mock_instance.nombre = "old"

        db.execute.return_value = _scalar_result(mock_instance)

        obj_in = {"nombre": "new"}
        result = await crud.update(db, id=expected_id, obj_in=obj_in)

        assert result is mock_instance
        assert mock_instance.nombre == "new"
        db.flush.assert_called()
        db.refresh.assert_called()

    @pytest.mark.asyncio
    async def test_update_not_found(self) -> None:
        """update retorna None cuando el registro no existe."""
        db = _make_db()
        crud = CRUDBase(Proyecto)
        db.execute.return_value = _scalar_result(None)

        result = await crud.update(db, id=uuid.uuid4(), obj_in={"nombre": "new"})

        assert result is None

    @pytest.mark.asyncio
    async def test_update_ignores_unknown_fields(self) -> None:
        """update ignora campos que no existen en el modelo."""
        db = _make_db()
        crud = CRUDBase(Proyecto)
        mock_instance = MagicMock(spec=Proyecto)
        mock_instance.id = uuid.uuid4()
        db.execute.return_value = _scalar_result(mock_instance)

        result = await crud.update(db, id=mock_instance.id, obj_in={"campo_falso": "val"})

        assert result is mock_instance


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseDelete
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseDelete:
    @pytest.mark.asyncio
    async def test_delete_found(self) -> None:
        """delete elimina el objeto y retorna True cuando existe."""
        db = _make_db()
        crud = CRUDBase(ADR)
        expected_id = uuid.uuid4()
        mock_instance = MagicMock(spec=ADR)
        mock_instance.id = expected_id
        db.execute.return_value = _scalar_result(mock_instance)

        result = await crud.delete(db, id=expected_id)

        assert result is True
        db.delete.assert_called_once_with(mock_instance)
        db.flush.assert_called()

    @pytest.mark.asyncio
    async def test_delete_not_found(self) -> None:
        """delete retorna False cuando el registro no existe."""
        db = _make_db()
        crud = CRUDBase(ADR)
        db.execute.return_value = _scalar_result(None)

        result = await crud.delete(db, id=uuid.uuid4())

        assert result is False
        db.delete.assert_not_called()


# ─────────────────────────────────────────────────────────────────────────────
# TestCRUDBaseSetattrs
# ─────────────────────────────────────────────────────────────────────────────


class TestCRUDBaseSetattrs:
    def test_setattrs_applies_existing_fields(self) -> None:
        """_setattrs actualiza solo campos que existen en el objeto."""
        crud = CRUDBase(Proyecto)
        obj = MagicMock(spec=Proyecto)
        obj.nombre = "old"

        crud._setattrs(obj, {"nombre": "new"})

        assert obj.nombre == "new"

    def test_setattrs_ignores_unknown_fields(self) -> None:
        """_setattrs ignora campos que no existen en el objeto."""
        crud = CRUDBase(Proyecto)
        obj = MagicMock(spec=Proyecto)
        # campo_raro no está en spec=Proyecto → hasattr devuelve False
        crud._setattrs(obj, {"campo_raro": "val"})
        # Si no lanza excepción, el test pasa
