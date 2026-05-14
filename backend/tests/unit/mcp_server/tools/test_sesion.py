"""Unit tests for backend.mcp_server.tools.sesion — mock-only, no DB/HTTP."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools.sesion import (
    respuesta_leer,
    respuesta_registrar,
    sesion_avanzar_ronda,
    sesion_cerrar,
    sesion_crear,
    sesion_leer,
    sesion_registrar_cierre,
    tanda_actualizar_aportes,
    tanda_crear,
    tanda_leer,
)
from backend.models.domain import EstadoSesion

MODULE = "backend.mcp_server.tools.sesion"


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _make_session_ctx(db: MagicMock):
    @asynccontextmanager
    async def _ctx():
        yield db
    return _ctx


def _mock_db() -> MagicMock:
    return MagicMock()


def _sesion(estado: EstadoSesion = EstadoSesion.ACTIVA, rondas: int = 0) -> MagicMock:
    s = MagicMock()
    s.id = uuid.uuid4()
    s.estado = estado
    s.numero_rondas = rondas
    s.cerrada_en = None
    return s


def _tanda() -> MagicMock:
    t = MagicMock()
    t.id = uuid.uuid4()
    return t


def _respuesta() -> MagicMock:
    r = MagicMock()
    r.id = uuid.uuid4()
    return r


FEATURE_ID = str(uuid.uuid4())
SESION_ID = str(uuid.uuid4())
TANDA_ID = str(uuid.uuid4())
ACTOR_ID = str(uuid.uuid4())


# ─── sesion_crear ──────────────────────────────────────────────────────────────

class TestSesionCrear:
    async def test_creates_sesion_and_serializes(self, mocker):
        db = _mock_db()
        sesion = _sesion()
        sesion_svc = mocker.patch(f"{MODULE}.sesion_service.create", new_callable=AsyncMock, return_value=sesion)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(sesion.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await sesion_crear(feature_id=FEATURE_ID)

        sesion_svc.assert_awaited_once()
        call_kwargs = sesion_svc.call_args
        assert call_kwargs[0][0] is db
        assert call_kwargs[1]["obj_in"]["feature_id"] == uuid.UUID(FEATURE_ID)
        assert call_kwargs[1]["obj_in"]["numero_rondas"] == 0
        ser.assert_called_once_with(sesion)
        assert result == {"id": str(sesion.id)}


# ─── sesion_leer ──────────────────────────────────────────────────────────────

class TestSesionLeer:
    async def test_returns_serialized_sesion(self, mocker):
        db = _mock_db()
        sesion = _sesion()
        mocker.patch(f"{MODULE}.sesion_service.get_activa", new_callable=AsyncMock, return_value=sesion)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(sesion.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await sesion_leer(feature_id=FEATURE_ID)

        ser.assert_called_once_with(sesion)
        assert result == {"id": str(sesion.id)}

    async def test_returns_none_when_no_sesion(self, mocker):
        db = _mock_db()
        mocker.patch(f"{MODULE}.sesion_service.get_activa", new_callable=AsyncMock, return_value=None)
        mocker.patch(f"{MODULE}._ser", return_value=None)
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await sesion_leer(feature_id=FEATURE_ID)
        assert result is None


# ─── sesion_avanzar_ronda ─────────────────────────────────────────────────────

class TestSesionAvanzarRonda:
    async def test_increments_rondas(self, mocker):
        db = _mock_db()
        sesion = _sesion(rondas=2)
        updated = _sesion(rondas=3)
        mocker.patch(f"{MODULE}.sesion_service.get", new_callable=AsyncMock, return_value=sesion)
        upd_mock = mocker.patch(f"{MODULE}.sesion_service.update", new_callable=AsyncMock, return_value=updated)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"numero_rondas": 3})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await sesion_avanzar_ronda(sesion_id=SESION_ID)

        upd_call = upd_mock.call_args
        assert upd_call[1]["obj_in"]["numero_rondas"] == 3
        ser.assert_called_once_with(updated)
        assert result == {"numero_rondas": 3}

    async def test_raises_when_not_found(self, mocker):
        db = _mock_db()
        mocker.patch(f"{MODULE}.sesion_service.get", new_callable=AsyncMock, return_value=None)
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        with pytest.raises(ValueError, match="no encontrada"):
            await sesion_avanzar_ronda(sesion_id=SESION_ID)


# ─── sesion_cerrar ────────────────────────────────────────────────────────────

class TestSesionCerrar:
    async def test_closes_sesion(self, mocker):
        db = _mock_db()
        sesion = _sesion(estado=EstadoSesion.ACTIVA)
        closed = _sesion(estado=EstadoSesion.CERRADA)
        mocker.patch(f"{MODULE}.sesion_service.get", new_callable=AsyncMock, return_value=sesion)
        upd_mock = mocker.patch(f"{MODULE}.sesion_service.update", new_callable=AsyncMock, return_value=closed)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"estado": "CERRADA"})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await sesion_cerrar(sesion_id=SESION_ID)

        upd_call = upd_mock.call_args
        assert upd_call[1]["obj_in"]["estado"] == EstadoSesion.CERRADA
        assert upd_call[1]["obj_in"]["cerrada_en"] is not None
        ser.assert_called_once_with(closed)
        assert result == {"estado": "CERRADA"}

    async def test_raises_when_not_found(self, mocker):
        db = _mock_db()
        mocker.patch(f"{MODULE}.sesion_service.get", new_callable=AsyncMock, return_value=None)
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        with pytest.raises(ValueError, match="no encontrada"):
            await sesion_cerrar(sesion_id=SESION_ID)

    async def test_raises_when_already_closed(self, mocker):
        db = _mock_db()
        sesion = _sesion(estado=EstadoSesion.CERRADA)
        mocker.patch(f"{MODULE}.sesion_service.get", new_callable=AsyncMock, return_value=sesion)
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        with pytest.raises(ValueError, match="ya está cerrada"):
            await sesion_cerrar(sesion_id=SESION_ID)


# ─── tanda_crear ──────────────────────────────────────────────────────────────

class TestTandaCrear:
    async def test_creates_tanda(self, mocker):
        db = _mock_db()
        tanda = _tanda()
        preguntas = {"worker_a": [{"id": "q1", "texto": "?"}]}
        tanda_svc = mocker.patch(f"{MODULE}.tanda_service.create", new_callable=AsyncMock, return_value=tanda)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(tanda.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await tanda_crear(sesion_id=SESION_ID, numero_ronda=1, preguntas_por_worker=preguntas)

        call = tanda_svc.call_args
        assert call[1]["obj_in"]["sesion_id"] == uuid.UUID(SESION_ID)
        assert call[1]["obj_in"]["numero_ronda"] == 1
        assert call[1]["obj_in"]["preguntas_por_worker"] == preguntas
        ser.assert_called_once_with(tanda)
        assert result == {"id": str(tanda.id)}


# ─── tanda_leer ───────────────────────────────────────────────────────────────

class TestTandaLeer:
    async def test_returns_list(self, mocker):
        db = _mock_db()
        tandas = [_tanda(), _tanda()]
        mocker.patch(f"{MODULE}.tanda_service.listar_por_sesion", new_callable=AsyncMock, return_value=tandas)
        ser = mocker.patch(f"{MODULE}._ser", return_value=[{"id": "x"}, {"id": "y"}])
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await tanda_leer(sesion_id=SESION_ID)

        ser.assert_called_once_with(tandas)
        assert result == [{"id": "x"}, {"id": "y"}]


# ─── tanda_actualizar_aportes ─────────────────────────────────────────────────

class TestTandaActualizarAportes:
    async def test_updates_aportes(self, mocker):
        db = _mock_db()
        tanda = _tanda()
        aportes = {"workers": [], "sub_critico": {}}
        mocker.patch(f"{MODULE}.tanda_service.actualizar_aportes", new_callable=AsyncMock, return_value=tanda)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(tanda.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await tanda_actualizar_aportes(tanda_id=TANDA_ID, aportes_workers=aportes)

        ser.assert_called_once_with(tanda)
        assert result == {"id": str(tanda.id)}

    async def test_raises_when_not_found(self, mocker):
        db = _mock_db()
        mocker.patch(f"{MODULE}.tanda_service.actualizar_aportes", new_callable=AsyncMock, return_value=None)
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        with pytest.raises(ValueError, match="no encontrada"):
            await tanda_actualizar_aportes(tanda_id=TANDA_ID, aportes_workers={})


# ─── respuesta_registrar ──────────────────────────────────────────────────────

class TestRespuestaRegistrar:
    async def test_creates_respuesta_and_marks_tanda(self, mocker):
        db = _mock_db()
        respuesta = _respuesta()
        resp_svc = mocker.patch(f"{MODULE}.respuesta_service.create", new_callable=AsyncMock, return_value=respuesta)
        marcar = mocker.patch(f"{MODULE}.tanda_service.marcar_respondida", new_callable=AsyncMock)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(respuesta.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        respuestas = {"q1": "respuesta 1"}
        result = await respuesta_registrar(tanda_id=TANDA_ID, actor_id=ACTOR_ID, respuestas=respuestas)

        resp_call = resp_svc.call_args
        assert resp_call[1]["obj_in"]["tanda_id"] == uuid.UUID(TANDA_ID)
        assert resp_call[1]["obj_in"]["actor_id"] == uuid.UUID(ACTOR_ID)
        assert resp_call[1]["obj_in"]["respuestas"] == respuestas
        marcar.assert_awaited_once_with(db, id=uuid.UUID(TANDA_ID))
        ser.assert_called_once_with(respuesta)
        assert result == {"id": str(respuesta.id)}


# ─── respuesta_leer ───────────────────────────────────────────────────────────

class TestRespuestaLeer:
    async def test_returns_first_respuesta(self, mocker):
        db = _mock_db()
        respuesta = _respuesta()
        mocker.patch(f"{MODULE}.respuesta_service.list", new_callable=AsyncMock, return_value=[respuesta])
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(respuesta.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await respuesta_leer(tanda_id=TANDA_ID)

        ser.assert_called_once_with(respuesta)
        assert result == {"id": str(respuesta.id)}

    async def test_returns_none_when_no_respuesta(self, mocker):
        db = _mock_db()
        mocker.patch(f"{MODULE}.respuesta_service.list", new_callable=AsyncMock, return_value=[])
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await respuesta_leer(tanda_id=TANDA_ID)
        assert result is None


# ─── sesion_registrar_cierre ──────────────────────────────────────────────────

class TestSesionRegistrarCierre:
    async def test_registers_cierre(self, mocker):
        db = _mock_db()
        sesion = _sesion()
        resumen = {"rondas_completadas": 3, "analisis_final": "ok"}
        svc = mocker.patch(f"{MODULE}.sesion_service.registrar_cierre", new_callable=AsyncMock, return_value=sesion)
        ser = mocker.patch(f"{MODULE}._ser", return_value={"id": str(sesion.id)})
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        result = await sesion_registrar_cierre(sesion_id=SESION_ID, resumen_cierre=resumen)

        svc.assert_awaited_once_with(db, id=uuid.UUID(SESION_ID), resumen_cierre=resumen)
        ser.assert_called_once_with(sesion)
        assert result == {"id": str(sesion.id)}

    async def test_raises_when_not_found(self, mocker):
        db = _mock_db()
        mocker.patch(f"{MODULE}.sesion_service.registrar_cierre", new_callable=AsyncMock, return_value=None)
        mocker.patch(f"{MODULE}.get_session", return_value=_make_session_ctx(db)())

        with pytest.raises(ValueError, match="no encontrada"):
            await sesion_registrar_cierre(sesion_id=SESION_ID, resumen_cierre={})
