"""Unit tests for grafo_3.routers.hitl."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from grafo_3.routers.hitl import router
from grafo_3.schemas import RespuestaHITLRequest


def _make_app():
    app = FastAPI()
    app.include_router(router)
    return app


class TestResponderHitl:
    def test_returns_duplicado_when_no_interrupt_activo(self):
        app = _make_app()
        with (
            patch("grafo_3.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
            patch("grafo_3.routers.hitl.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            client = TestClient(app)
            payload = {
                "interrupt_id": str(uuid4()),
                "tipo": "APROBAR_PLAN",
                "payload": {},
            }
            resp = client.post("/features/feat-1/hitl/responder", json=payload)

        assert resp.status_code == 200
        assert resp.json()["status"] == "DUPLICADO_IGNORADO"

    def test_returns_duplicado_when_already_processed(self):
        app = _make_app()
        interrupt_id = str(uuid4())
        with (
            patch("grafo_3.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value={"id": interrupt_id}),
            patch("grafo_3.routers.hitl.marcar_procesado", new_callable=AsyncMock, return_value=False),
            patch("grafo_3.routers.hitl.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            client = TestClient(app)
            payload = {
                "interrupt_id": str(uuid4()),
                "tipo": "APROBAR_PLAN",
                "payload": {},
            }
            resp = client.post("/features/feat-1/hitl/responder", json=payload)

        assert resp.status_code == 200
        assert resp.json()["status"] == "DUPLICADO_IGNORADO"

    def test_returns_aceptado_on_valid_interrupt(self):
        app = _make_app()
        interrupt_id = str(uuid4())
        with (
            patch("grafo_3.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value={"id": interrupt_id}),
            patch("grafo_3.routers.hitl.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_3.routers.hitl.reanudar_grafo_3", new_callable=AsyncMock),
            patch("grafo_3.routers.hitl.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            client = TestClient(app)
            payload = {
                "interrupt_id": str(uuid4()),
                "tipo": "APROBAR_PLAN",
                "payload": {},
            }
            resp = client.post("/features/feat-1/hitl/responder", json=payload)

        assert resp.status_code == 200
        assert resp.json()["status"] == "ACEPTADO"


class TestObtenerInterruptActivo:
    def test_returns_interrupt_dict(self):
        app = _make_app()
        interrupt_data = {"id": "int-1", "tipo": "PLAN_REVISION"}
        with patch("grafo_3.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=interrupt_data):
            client = TestClient(app)
            resp = client.get("/features/feat-1/hitl/activo")

        assert resp.status_code == 200
        assert resp.json()["id"] == "int-1"

    def test_returns_empty_dict_when_none(self):
        app = _make_app()
        with patch("grafo_3.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=None):
            client = TestClient(app)
            resp = client.get("/features/feat-1/hitl/activo")

        assert resp.status_code == 200
        assert resp.json() == {}


class TestObtenerHus:
    def test_returns_empty_when_no_plan_id(self):
        app = _make_app()
        client = TestClient(app)
        resp = client.get("/features/feat-1/hus")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_hus_for_plan(self):
        app = _make_app()
        with patch("grafo_3.routers.hitl.leer_hus", new_callable=AsyncMock, return_value=[{"id": "hu-1"}]):
            client = TestClient(app)
            resp = client.get("/features/feat-1/hus?plan_id=plan-1")

        assert resp.status_code == 200
        assert resp.json()[0]["id"] == "hu-1"
