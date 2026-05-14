"""Unit tests for backend/api/routers/criterios.py — ≥90% coverage."""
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


criterios_module = _load("criterios")
_svc = sys.modules["backend.services"].criterio_service

HU_ID       = uuid.UUID("11111111-1111-1111-1111-111111111111")
CRITERIO_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")


def _make_crit(**ov):
    base = dict(id=CRITERIO_ID, hu_id=HU_ID, escenario="EXITOSO",
                dado="un usuario", cuando="hace algo", entonces="ve resultado")
    base.update(ov)
    return type("Crit", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(criterios_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_criterio(client):
    _svc.create.return_value = _make_crit()
    body = dict(hu_id=str(HU_ID), escenario="EXITOSO", dado="X", cuando="Y", entonces="Z")
    resp = await client.post("/criterios-gherkin/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_criterios_all(client):
    _svc.list.return_value = []
    resp = await client.get("/criterios-gherkin/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_criterios_por_hu(client):
    _svc.listar_por_hu.return_value = []
    resp = await client.get(f"/criterios-gherkin/?hu_id={HU_ID}")
    assert resp.status_code == 200
    _svc.listar_por_hu.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_criterio_found(client):
    _svc.get.return_value = _make_crit()
    resp = await client.get(f"/criterios-gherkin/{CRITERIO_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_criterio_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/criterios-gherkin/{CRITERIO_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_criterio_found(client):
    _svc.update.return_value = _make_crit()
    resp = await client.put(f"/criterios-gherkin/{CRITERIO_ID}", json={"dado": "nuevo"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_criterio_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/criterios-gherkin/{CRITERIO_ID}", json={"dado": "X"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_criterio_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/criterios-gherkin/{CRITERIO_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_criterio_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/criterios-gherkin/{CRITERIO_ID}")
    assert resp.status_code == 404
