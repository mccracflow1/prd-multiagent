"""Unit tests for grafo_0.routers.hitl."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from grafo_0.routers.hitl import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)

_FEAT = "feat-abc-123"
_INT_ID = str(uuid.uuid4())

_ACTIVE_INTERRUPT = {
    "id": _INT_ID,
    "tipo": "DIAGNOSTICO_REVISION",
    "estado": "ESPERANDO_RESPUESTA",
    "payload": {},
}

_VALID_BODY = {
    "interrupt_id": _INT_ID,
    "tipo": "CONFIRMACION",
    "payload": {},
}


# ---------------------------------------------------------------------------
# GET /features/{feature_id}/hitl/activo
# ---------------------------------------------------------------------------

def test_get_interrupt_activo_returns_interrupt():
    with patch(
        "grafo_0.routers.hitl.leer_interrupt_activo",
        new=AsyncMock(return_value=_ACTIVE_INTERRUPT),
    ):
        resp = client.get(f"/features/{_FEAT}/hitl/activo")

    assert resp.status_code == 200
    assert resp.json()["id"] == _INT_ID


def test_get_interrupt_activo_returns_null_when_none():
    with patch(
        "grafo_0.routers.hitl.leer_interrupt_activo",
        new=AsyncMock(return_value=None),
    ):
        resp = client.get(f"/features/{_FEAT}/hitl/activo")

    assert resp.status_code == 200
    assert resp.json() is None


# ---------------------------------------------------------------------------
# POST /features/{feature_id}/hitl/responder
# ---------------------------------------------------------------------------

def test_responder_404_when_no_active_interrupt():
    with patch(
        "grafo_0.routers.hitl.leer_interrupt_activo",
        new=AsyncMock(return_value=None),
    ):
        resp = client.post(f"/features/{_FEAT}/hitl/responder", json=_VALID_BODY)

    assert resp.status_code == 404


def test_responder_409_when_interrupt_id_mismatch():
    wrong_interrupt = {**_ACTIVE_INTERRUPT, "id": str(uuid.uuid4())}
    with patch(
        "grafo_0.routers.hitl.leer_interrupt_activo",
        new=AsyncMock(return_value=wrong_interrupt),
    ):
        resp = client.post(f"/features/{_FEAT}/hitl/responder", json=_VALID_BODY)

    assert resp.status_code == 409


def test_responder_returns_aceptado_when_processed():
    import asyncio

    mock_task = MagicMock()

    with (
        patch("grafo_0.routers.hitl.leer_interrupt_activo", new=AsyncMock(return_value=_ACTIVE_INTERRUPT)),
        patch("grafo_0.routers.hitl.marcar_procesado", new=AsyncMock(return_value=True)),
        patch("grafo_0.servicios.lanzador.reanudar_grafo_0", new=AsyncMock()),
        patch("asyncio.create_task", return_value=mock_task),
        patch("grafo_0.transporte.ws_manager.ws_manager"),
    ):
        resp = client.post(f"/features/{_FEAT}/hitl/responder", json=_VALID_BODY)

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ACEPTADO"
    assert data["interrupt_id"] == _INT_ID


def test_responder_returns_duplicado_ignorado_when_already_processed():
    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.routers.hitl.leer_interrupt_activo", new=AsyncMock(return_value=_ACTIVE_INTERRUPT)),
        patch("grafo_0.routers.hitl.marcar_procesado", new=AsyncMock(return_value=False)),
        patch("grafo_0.transporte.ws_manager.ws_manager", mock_ws),
        patch("grafo_0.transporte.evento_ws.build_evento", return_value=MagicMock()),
    ):
        resp = client.post(f"/features/{_FEAT}/hitl/responder", json=_VALID_BODY)

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "DUPLICADO_IGNORADO"


def test_responder_invalid_body_returns_422():
    resp = client.post(f"/features/{_FEAT}/hitl/responder", json={"invalid": True})
    assert resp.status_code == 422


def test_responder_correccion_tipo():
    body = {
        "interrupt_id": _INT_ID,
        "tipo": "CORRECCION",
        "payload": {"correcciones": "Ajustar el alcance"},
    }
    with (
        patch("grafo_0.routers.hitl.leer_interrupt_activo", new=AsyncMock(return_value=_ACTIVE_INTERRUPT)),
        patch("grafo_0.routers.hitl.marcar_procesado", new=AsyncMock(return_value=True)),
        patch("asyncio.create_task", return_value=MagicMock()),
        patch("grafo_0.transporte.ws_manager.ws_manager"),
    ):
        resp = client.post(f"/features/{_FEAT}/hitl/responder", json=body)

    assert resp.status_code == 200
    assert resp.json()["status"] == "ACEPTADO"
