"""Unit tests for grafo_4.routers.hitl."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@asynccontextmanager
async def _noop_lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield


def _make_client(extra_patches=None):
    """Create a TestClient with lifespan disabled."""
    patches = [
        patch("grafo_4.app.lifespan", new=_noop_lifespan),
    ]
    if extra_patches:
        patches.extend(extra_patches)
    return patches


class TestResponderHitl:
    def test_aceptado_when_interrupt_active(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.hitl.leer_interrupt_activo",
                  new_callable=AsyncMock, return_value={"id": "int-1", "tipo": "PRD_REVISION"}),
            patch("grafo_4.routers.hitl.marcar_procesado",
                  new_callable=AsyncMock, return_value=True),
            patch("grafo_4.routers.hitl.reanudar_prd", new_callable=AsyncMock),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.post("/prds/prd-1/hitl/responder", json={
                    "interrupt_id": "int-1",
                    "tipo": "APROBADO",
                    "payload": {},
                })
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACEPTADO"

    def test_duplicado_when_no_interrupt(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.hitl.leer_interrupt_activo",
                  new_callable=AsyncMock, return_value=None),
            patch("grafo_4.routers.hitl.ws_manager.broadcast",
                  new_callable=AsyncMock, return_value=None),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.post("/prds/prd-2/hitl/responder", json={
                    "interrupt_id": "int-2",
                    "tipo": "APROBADO",
                    "payload": {},
                })
        assert resp.status_code == 200
        assert resp.json()["status"] == "DUPLICADO_IGNORADO"

    def test_duplicado_when_marcar_returns_false(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.hitl.leer_interrupt_activo",
                  new_callable=AsyncMock, return_value={"id": "int-3"}),
            patch("grafo_4.routers.hitl.marcar_procesado",
                  new_callable=AsyncMock, return_value=False),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.post("/prds/prd-3/hitl/responder", json={
                    "interrupt_id": "int-3",
                    "tipo": "REVISION_PUNTUAL",
                    "payload": {},
                })
        assert resp.status_code == 200
        assert resp.json()["status"] == "DUPLICADO_IGNORADO"

    def test_obtener_interrupt_activo(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.hitl.leer_interrupt_activo",
                  new_callable=AsyncMock, return_value={"id": "int-1"}),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.get("/prds/prd-1/hitl/activo")
        assert resp.status_code == 200
        assert resp.json()["id"] == "int-1"

    def test_obtener_interrupt_activo_none(self):
        """Returns empty dict when no active interrupt."""
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.hitl.leer_interrupt_activo",
                  new_callable=AsyncMock, return_value=None),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.get("/prds/prd-99/hitl/activo")
        assert resp.status_code == 200
        assert resp.json() == {}
