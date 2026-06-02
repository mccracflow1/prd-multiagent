"""Unit tests for backend/api/routers/tandas.py — ≥90% coverage."""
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


tandas_module = _load("tandas")
_svc = sys.modules["backend.services"].tanda_service

SESION_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
TANDA_ID  = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR   = "2024-01-01T12:00:00+00:00"


def _make_tanda(**ov):
    base = dict(id=TANDA_ID, sesion_id=SESION_ID, numero_ronda=1,
                preguntas_por_worker={}, aportes_workers=None, estado="PENDIENTE", creada_en=NOW_STR)
    base.update(ov)
    return type("Tanda", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(tandas_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_tanda(client):
    _svc.create.return_value = _make_tanda()
    body = dict(sesion_id=str(SESION_ID), numero_ronda=1)
    resp = await client.post("/tandas-preguntas/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_tandas_all(client):
    _svc.list.return_value = []
    resp = await client.get("/tandas-preguntas/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_tandas_por_sesion(client):
    _svc.listar_por_sesion.return_value = []
    resp = await client.get(f"/tandas-preguntas/?sesion_id={SESION_ID}")
    assert resp.status_code == 200
    _svc.listar_por_sesion.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_tanda_found(client):
    _svc.get.return_value = _make_tanda()
    resp = await client.get(f"/tandas-preguntas/{TANDA_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_tanda_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/tandas-preguntas/{TANDA_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_tanda_found(client):
    _svc.update.return_value = _make_tanda()
    resp = await client.put(f"/tandas-preguntas/{TANDA_ID}", json={"estado": "RESPONDIDA"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_tanda_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/tandas-preguntas/{TANDA_ID}", json={"estado": "RESPONDIDA"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_tanda_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/tandas-preguntas/{TANDA_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_tanda_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/tandas-preguntas/{TANDA_ID}")
    assert resp.status_code == 404
