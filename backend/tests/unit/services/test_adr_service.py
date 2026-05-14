"""Tests unitarios para ADRService."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.domain import ADR, AlcanceADR, CapaADR, EstadoADR
from backend.services.adr import ADRService


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _make_db() -> AsyncSession:
    db = MagicMock(spec=AsyncSession)
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    db.add = MagicMock()
    return db


def _scalar_result(value):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = value
    return mock_result


def _scalars_result(items: list):
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = items
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    return mock_result


# ─────────────────────────────────────────────────────────────────────────────
# Tests get_by_titulo
# ─────────────────────────────────────────────────────────────────────────────


class TestADRServiceGetByTitulo:
    @pytest.mark.asyncio
    async def test_get_by_titulo_found(self) -> None:
        """get_by_titulo retorna el ADR cuando existe."""
        service = ADRService()
        feature_id = uuid.uuid4()
        titulo = "ADR-001"

        mock_adr = MagicMock(spec=ADR)
        mock_adr.id = uuid.uuid4()
        mock_adr.titulo = titulo

        db = _make_db()
        db.execute.return_value = _scalar_result(mock_adr)

        result = await service.get_by_titulo(db, feature_id=feature_id, titulo=titulo)

        assert result is mock_adr
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_by_titulo_not_found(self) -> None:
        """get_by_titulo retorna None cuando no existe."""
        service = ADRService()
        feature_id = uuid.uuid4()
        db = _make_db()
        db.execute.return_value = _scalar_result(None)

        result = await service.get_by_titulo(db, feature_id=feature_id, titulo="X")

        assert result is None


# ─────────────────────────────────────────────────────────────────────────────
# Tests build_condiciones_alcance
# ─────────────────────────────────────────────────────────────────────────────


class TestBuildCondicionesAlcance:
    @pytest.mark.asyncio
    async def test_sin_feature_id_devuelve_dos_condiciones(self) -> None:
        """Sin feature_id construye condiciones GLOBAL + PROYECTO."""
        service = ADRService()
        proyecto_id = uuid.uuid4()

        condiciones = await service._build_condiciones_alcance(proyecto_id)

        assert len(condiciones) == 2

    @pytest.mark.asyncio
    async def test_con_feature_id_devuelve_tres_condiciones(self) -> None:
        """Con feature_id añade condición FEATURE."""
        service = ADRService()
        proyecto_id = uuid.uuid4()
        feature_id = uuid.uuid4()

        condiciones = await service._build_condiciones_alcance(proyecto_id, feature_id)

        assert len(condiciones) == 3


# ─────────────────────────────────────────────────────────────────────────────
# Tests upsert
# ─────────────────────────────────────────────────────────────────────────────


class TestADRServiceUpsert:
    @pytest.mark.asyncio
    async def test_upsert_crea_nuevo_cuando_no_existe(self) -> None:
        """upsert crea un ADR nuevo cuando no existe uno con (feature_id, titulo)."""
        service = ADRService()
        obj_in = {
            "feature_id": uuid.uuid4(),
            "titulo": "ADR-NUEVO",
            "alcance": AlcanceADR.GLOBAL,
            "estado": EstadoADR.BORRADOR,
        }

        mock_created = MagicMock(spec=ADR)
        mock_created.id = uuid.uuid4()

        db = _make_db()
        # get_by_titulo retorna None → no existe
        db.execute.return_value = _scalar_result(None)

        calls = {}

        async def fake_create(db_, *, obj_in_):
            calls["created"] = True
            return mock_created

        service.create = lambda db_, *, obj_in: (setattr(calls, "created", True) or mock_created)  # type: ignore

        # Patcheamos create directamente
        original_create = service.create

        created_objs = []

        async def patched_create(db_, *, obj_in):
            created_objs.append(obj_in)
            return mock_created

        service.create = patched_create  # type: ignore

        result = await service.upsert(db, obj_in=obj_in)

        assert result is mock_created
        assert len(created_objs) == 1

    @pytest.mark.asyncio
    async def test_upsert_actualiza_existente(self) -> None:
        """upsert actualiza cuando encuentra (feature_id, titulo)."""
        service = ADRService()
        existing_id = uuid.uuid4()
        feature_id = uuid.uuid4()

        mock_existing = MagicMock(spec=ADR)
        mock_existing.id = existing_id
        mock_existing.estado = EstadoADR.BORRADOR

        mock_updated = MagicMock(spec=ADR)
        mock_updated.id = existing_id

        update_calls = []

        async def fake_update(db_, *, id, obj_in):
            update_calls.append({"id": id, "obj_in": obj_in})
            return mock_updated

        db = _make_db()
        db.execute.return_value = _scalar_result(mock_existing)
        service.update = fake_update  # type: ignore

        obj_in = {
            "feature_id": feature_id,
            "titulo": "ADR-EXISTENTE",
            "alcance": AlcanceADR.GLOBAL,
            "estado": EstadoADR.APROBADO,
        }

        result = await service.upsert(db, obj_in=obj_in)

        assert result is mock_updated
        assert len(update_calls) == 1

    @pytest.mark.asyncio
    async def test_upsert_sin_feature_id_o_titulo_no_busca(self) -> None:
        """upsert sin feature_id o titulo crea directamente sin buscar existente."""
        service = ADRService()

        mock_created = MagicMock(spec=ADR)
        created_objs = []

        async def patched_create(db_, *, obj_in):
            created_objs.append(obj_in)
            return mock_created

        service.create = patched_create  # type: ignore

        db = _make_db()

        obj_in = {"titulo": "SIN FEATURE", "alcance": AlcanceADR.GLOBAL}
        result = await service.upsert(db, obj_in=obj_in)

        assert result is mock_created
        # No debería haber llamado execute para buscar (feature_id es None)
        db.execute.assert_not_called()

    @pytest.mark.asyncio
    async def test_upsert_no_degrada_estado_aprobado(self) -> None:
        """upsert no degrada estado APROBADO a BORRADOR en actualización."""
        service = ADRService()
        existing_id = uuid.uuid4()
        feature_id = uuid.uuid4()

        mock_existing = MagicMock(spec=ADR)
        mock_existing.id = existing_id
        mock_existing.estado = EstadoADR.APROBADO

        update_call_args = {}

        async def fake_update(db_, *, id, obj_in):
            update_call_args["id"] = id
            update_call_args["obj_in"] = dict(obj_in)
            return mock_existing

        db = _make_db()
        db.execute.return_value = _scalar_result(mock_existing)
        service.update = fake_update  # type: ignore

        obj_in = {
            "feature_id": feature_id,
            "titulo": "ADR-APROBADO",
            "estado": EstadoADR.BORRADOR,  # intento de degradar
        }

        await service.upsert(db, obj_in=obj_in)

        # El estado BORRADOR debe haber sido eliminado de los campos a actualizar
        assert update_call_args["obj_in"].get("estado") != EstadoADR.BORRADOR


# ─────────────────────────────────────────────────────────────────────────────
# Tests _actualizar_sin_degradar
# ─────────────────────────────────────────────────────────────────────────────


class TestActualizarSinDegr:
    @pytest.mark.asyncio
    async def test_no_quita_estado_si_no_es_aprobado(self) -> None:
        """_actualizar_sin_degradar conserva el estado si el existente NO es APROBADO."""
        service = ADRService()

        existente = MagicMock(spec=ADR)
        existente.id = uuid.uuid4()
        existente.estado = EstadoADR.BORRADOR

        update_calls = []

        async def fake_update(db_, *, id, obj_in):
            update_calls.append(obj_in)
            return existente

        service.update = fake_update  # type: ignore
        db = _make_db()

        await service._actualizar_sin_degradar(db, existente, {"estado": EstadoADR.APROBADO})

        assert "estado" in update_calls[0]


# ─────────────────────────────────────────────────────────────────────────────
# Tests listar
# ─────────────────────────────────────────────────────────────────────────────


class TestADRServiceListar:
    @pytest.mark.asyncio
    async def test_listar_por_feature_retorna_lista(self) -> None:
        """listar_por_feature retorna la lista de ADRs ejecutando la query."""
        service = ADRService()
        feature_id = uuid.uuid4()
        mock_adrs = [MagicMock(spec=ADR), MagicMock(spec=ADR)]

        db = _make_db()
        db.execute.return_value = _scalars_result(mock_adrs)

        result = await service.listar_por_feature(db, feature_id=feature_id)

        assert result == mock_adrs
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_por_feature_vacia(self) -> None:
        """listar_por_feature retorna lista vacía cuando no hay ADRs."""
        service = ADRService()
        db = _make_db()
        db.execute.return_value = _scalars_result([])

        result = await service.listar_por_feature(db, feature_id=uuid.uuid4())

        assert result == []

    @pytest.mark.asyncio
    async def test_listar_por_proyecto_retorna_lista(self) -> None:
        """listar_por_proyecto retorna los ADRs del proyecto."""
        service = ADRService()
        proyecto_id = uuid.uuid4()
        mock_adrs = [MagicMock(spec=ADR)]

        db = _make_db()
        db.execute.return_value = _scalars_result(mock_adrs)

        result = await service.listar_por_proyecto(db, proyecto_id=proyecto_id)

        assert result == mock_adrs
        db.execute.assert_called_once()


# ─────────────────────────────────────────────────────────────────────────────
# Tests consulta grafo
# ─────────────────────────────────────────────────────────────────────────────


class TestADRServiceConsultaGrafo:
    @pytest.mark.asyncio
    async def test_consulta_inicial_grafo_sin_feature_id(self) -> None:
        """consulta_inicial_grafo sin feature_id devuelve lista (puede ser vacía)."""
        service = ADRService()
        proyecto_id = uuid.uuid4()

        db = _make_db()
        db.execute.return_value = _scalars_result([])

        result = await service.consulta_inicial_grafo(db, proyecto_id=proyecto_id)

        assert isinstance(result, list)
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_consulta_inicial_grafo_con_feature_id(self) -> None:
        """consulta_inicial_grafo con feature_id incluye condición extra."""
        service = ADRService()
        proyecto_id = uuid.uuid4()
        feature_id = uuid.uuid4()

        db = _make_db()
        db.execute.return_value = _scalars_result([])

        result = await service.consulta_inicial_grafo(
            db, proyecto_id=proyecto_id, feature_id=feature_id
        )

        assert isinstance(result, list)
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_consulta_inicial_grafo_retorna_adrs(self) -> None:
        """consulta_inicial_grafo retorna los ADRs correctamente."""
        service = ADRService()
        proyecto_id = uuid.uuid4()
        mock_adrs = [MagicMock(spec=ADR)]

        db = _make_db()
        db.execute.return_value = _scalars_result(mock_adrs)

        result = await service.consulta_inicial_grafo(db, proyecto_id=proyecto_id)

        assert result == mock_adrs

    @pytest.mark.asyncio
    async def test_consulta_por_capa_retorna_lista(self) -> None:
        """consulta_por_capa devuelve la lista filtrada por capa."""
        service = ADRService()
        proyecto_id = uuid.uuid4()
        capas = [CapaADR.BACKEND, CapaADR.FRONTEND]

        db = _make_db()
        db.execute.return_value = _scalars_result([])

        result = await service.consulta_por_capa(
            db, proyecto_id=proyecto_id, capas=capas
        )

        assert isinstance(result, list)
        db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_consulta_por_capa_con_feature_id(self) -> None:
        """consulta_por_capa con feature_id incluye condición de feature."""
        service = ADRService()
        proyecto_id = uuid.uuid4()
        feature_id = uuid.uuid4()
        capas = [CapaADR.INFRA]

        mock_adrs = [MagicMock(spec=ADR)]
        db = _make_db()
        db.execute.return_value = _scalars_result(mock_adrs)

        result = await service.consulta_por_capa(
            db, proyecto_id=proyecto_id, feature_id=feature_id, capas=capas
        )

        assert result == mock_adrs
