"""Unit tests for backend/api/routers/prds.py — ≥90% coverage."""
from __future__ import annotations

import importlib.util
import sys
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

_ROUTER_DIR = Path(__file__).parent.parent.parent.parent.parent / "api" / "routers"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(
        f"backend.api.routers.{name}", _ROUTER_DIR / f"{name}.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"backend.api.routers.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


prds_module = _load("prds")
_psvc = sys.modules["backend.services"].prd_service
_hsvc = sys.modules["backend.services"].historia_service

FEATURE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
PRD_ID     = uuid.UUID("44444444-4444-4444-4444-444444444444")
USER_ID    = uuid.UUID("55555555-5555-5555-5555-555555555555")
HU_ID      = uuid.UUID("66666666-6666-6666-6666-666666666666")
NOW_STR    = "2024-01-01T12:00:00+00:00"


def _make_hu_mock(hu_id=None):
    oid = hu_id or HU_ID
    return type("HU", (), {"id": oid})()


def _make_prd(estado="EN_CONSTRUCCION", historias=None, **ov):
    base = dict(
        id=PRD_ID, feature_id=FEATURE_ID,
        contenido_markdown="# PRD", conflictos_detectados=None,
        feedback_revision=None, estado=estado, estado_feedback=None,
        version=1, aprobado_por=None, aprobado_en=None, creado_en=NOW_STR,
        historias=historias or [],
    )
    base.update(ov)
    return type("PRD", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(prds_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


# ── POST / ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_crear_prd_sin_hu_ids(client):
    _psvc.create.return_value = _make_prd()
    body = dict(feature_id=str(FEATURE_ID), contenido_markdown="# PRD")
    resp = await client.post("/prds/", json=body)
    assert resp.status_code == 201
    _psvc.asociar_historias.assert_not_awaited()


@pytest.mark.asyncio
async def test_crear_prd_con_hu_ids(client):
    _psvc.create.return_value = _make_prd()
    _psvc.asociar_historias.return_value = None
    body = dict(feature_id=str(FEATURE_ID), hu_ids=[str(HU_ID)])
    resp = await client.post("/prds/", json=body)
    assert resp.status_code == 201
    _psvc.asociar_historias.assert_awaited()


# ── GET / ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_listar_prds_all(client):
    _psvc.list.return_value = []
    resp = await client.get("/prds/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_prds_por_feature(client):
    _psvc.listar_por_feature.return_value = []
    resp = await client.get(f"/prds/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    _psvc.listar_por_feature.assert_awaited()


# ── GET /{prd_id} ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_obtener_prd_found(client):
    _psvc.get.return_value = _make_prd()
    resp = await client.get(f"/prds/{PRD_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_prd_not_found(client):
    _psvc.get.return_value = None
    resp = await client.get(f"/prds/{PRD_ID}")
    assert resp.status_code == 404


# ── PUT /{prd_id} ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_actualizar_prd_found(client):
    _psvc.update.return_value = _make_prd()
    resp = await client.put(f"/prds/{PRD_ID}", json={"version": 2})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_prd_not_found(client):
    _psvc.update.return_value = None
    resp = await client.put(f"/prds/{PRD_ID}", json={"version": 2})
    assert resp.status_code == 404


# ── PATCH /{prd_id}/estado ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_aprobar_prd_success_sin_historias(client):
    _psvc.get.return_value = _make_prd(estado="EN_CONSTRUCCION", historias=[])
    _psvc.aprobar.return_value = _make_prd(estado="APROBADO", historias=[])
    resp = await client.patch(f"/prds/{PRD_ID}/estado?aprobado_por={USER_ID}")
    assert resp.status_code == 200
    _hsvc.marcar_con_prd.assert_not_awaited()


@pytest.mark.asyncio
async def test_aprobar_prd_success_con_historias(client):
    hu = _make_hu_mock()
    _psvc.get.return_value = _make_prd(estado="EN_CONSTRUCCION", historias=[hu])
    _psvc.aprobar.return_value = _make_prd(estado="APROBADO", historias=[hu])
    _hsvc.marcar_con_prd.return_value = None
    resp = await client.patch(f"/prds/{PRD_ID}/estado?aprobado_por={USER_ID}")
    assert resp.status_code == 200
    _hsvc.marcar_con_prd.assert_awaited()


@pytest.mark.asyncio
async def test_aprobar_prd_not_found(client):
    _psvc.get.return_value = None
    resp = await client.patch(f"/prds/{PRD_ID}/estado?aprobado_por={USER_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_aprobar_prd_ya_aprobado(client):
    _EstadoPRD = sys.modules["backend.models.domain"].EstadoPRD
    _psvc.get.return_value = _make_prd(estado=_EstadoPRD.APROBADO)
    resp = await client.patch(f"/prds/{PRD_ID}/estado?aprobado_por={USER_ID}")
    assert resp.status_code == 409


# ── POST /{prd_id}/feedback ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_feedback_prd_success(client):
    _psvc.get.return_value = _make_prd()
    _psvc.registrar_feedback.return_value = _make_prd()
    body = dict(tipo="REVISION_PUNTUAL", comentarios="Ajustar sección 2")
    resp = await client.post(f"/prds/{PRD_ID}/feedback", json=body)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_feedback_prd_not_found(client):
    _psvc.get.return_value = None
    body = dict(tipo="REVISION_PUNTUAL", comentarios="X")
    resp = await client.post(f"/prds/{PRD_ID}/feedback", json=body)
    assert resp.status_code == 404


# ── DELETE /{prd_id} ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_eliminar_prd_success(client):
    _psvc.delete.return_value = True
    resp = await client.delete(f"/prds/{PRD_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_prd_not_found(client):
    _psvc.delete.return_value = False
    resp = await client.delete(f"/prds/{PRD_ID}")
    assert resp.status_code == 404
