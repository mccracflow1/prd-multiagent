"""Unit tests for backend/api/routers/respuestas.py — ≥90% coverage."""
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


respuestas_module = _load("respuestas")
_rsvc  = sys.modules["backend.services"].respuesta_service
_tsvc  = sys.modules["backend.services"].tanda_service

TANDA_ID    = uuid.UUID("11111111-1111-1111-1111-111111111111")
ACTOR_ID    = uuid.UUID("22222222-2222-2222-2222-222222222222")
RESP_ID     = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR     = "2024-01-01T12:00:00+00:00"


def _make_resp(**ov):
    base = dict(id=RESP_ID, tanda_id=TANDA_ID, actor_id=ACTOR_ID, respuestas={}, respondida_en=NOW_STR)
    base.update(ov)
    return type("Resp", (), base)()


def _make_tanda(respuesta=None):
    return type("Tanda", (), {"id": TANDA_ID, "respuesta": respuesta})()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(respuestas_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_respuesta(client):
    _rsvc.create.return_value = _make_resp()
    _tsvc.marcar_respondida.return_value = None
    body = dict(tanda_id=str(TANDA_ID), actor_id=str(ACTOR_ID), respuestas={})
    resp = await client.post("/respuestas-humano/", json=body)
    assert resp.status_code == 201
    _tsvc.marcar_respondida.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_respuesta_found(client):
    _rsvc.get.return_value = _make_resp()
    resp = await client.get(f"/respuestas-humano/{RESP_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_respuesta_not_found(client):
    _rsvc.get.return_value = None
    resp = await client.get(f"/respuestas-humano/{RESP_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_respuesta_de_tanda_found_with_respuesta(client):
    _tsvc.get.return_value = _make_tanda(respuesta=_make_resp())
    resp = await client.get(f"/tandas-preguntas/{TANDA_ID}/respuesta")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_respuesta_de_tanda_found_no_respuesta(client):
    _tsvc.get.return_value = _make_tanda(respuesta=None)
    resp = await client.get(f"/tandas-preguntas/{TANDA_ID}/respuesta")
    assert resp.status_code == 200
    assert resp.json() is None


@pytest.mark.asyncio
async def test_get_respuesta_de_tanda_not_found(client):
    _tsvc.get.return_value = None
    resp = await client.get(f"/tandas-preguntas/{TANDA_ID}/respuesta")
    assert resp.status_code == 404
