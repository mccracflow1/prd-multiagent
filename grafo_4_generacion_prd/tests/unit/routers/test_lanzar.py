"""Unit tests for grafo_4.routers.lanzar."""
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


class TestLanzarGrafo:
    def test_lanzar_returns_202(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.lanzar.lanzar_prd", return_value=("prd-123", MagicMock())),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.post("/prds/generar", json={
                    "feature_id": "feat-1",
                    "proyecto_id": "proj-1",
                    "hu_ids": ["hu-1"],
                })
        assert resp.status_code == 202
        assert resp.json()["prd_id"] == "prd-123"

    def test_lanzar_500_on_exception(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.lanzar.lanzar_prd", side_effect=RuntimeError("fail")),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.post("/prds/generar", json={
                    "feature_id": "feat-1",
                    "proyecto_id": "proj-1",
                    "hu_ids": ["hu-1"],
                })
        assert resp.status_code == 500

    def test_continuar_returns_202(self):
        with (
            patch("grafo_4.app.lifespan", new=_noop_lifespan),
            patch("grafo_4.routers.lanzar.continuar_prd", return_value=MagicMock()),
        ):
            from grafo_4.app import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=False) as client:
                resp = client.post("/prds/prd-1/continuar")
        assert resp.status_code == 202
