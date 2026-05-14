"""Unit tests for grafo_3.routers.lanzar."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from grafo_3.routers.lanzar import router


def _make_app():
    app = FastAPI()
    app.include_router(router)
    return app


class TestLanzarGrafo:
    def test_returns_202_lanzado(self):
        app = _make_app()
        with patch("grafo_3.routers.lanzar.lanzar_grafo_3", return_value=MagicMock()):
            client = TestClient(app)
            resp = client.post("/features/feat-1/lanzar", json={"feature_id": "feat-1", "proyecto_id": "proj-1"})

        assert resp.status_code == 202
        assert resp.json()["status"] == "LANZADO"
        assert resp.json()["feature_id"] == "feat-1"

    def test_returns_500_on_error(self):
        app = _make_app()
        with patch("grafo_3.routers.lanzar.lanzar_grafo_3", side_effect=RuntimeError("graph not init")):
            client = TestClient(app)
            resp = client.post("/features/feat-1/lanzar", json={"feature_id": "feat-1"})

        assert resp.status_code == 500


class TestContinuarGrafo:
    def test_returns_202_continuando(self):
        app = _make_app()
        with patch("grafo_3.routers.lanzar.continuar_grafo_3", return_value=MagicMock()):
            client = TestClient(app)
            resp = client.post("/features/feat-1/continuar")

        assert resp.status_code == 202
        assert resp.json()["status"] == "CONTINUANDO"

    def test_returns_500_on_error(self):
        app = _make_app()
        with patch("grafo_3.routers.lanzar.continuar_grafo_3", side_effect=RuntimeError("not init")):
            client = TestClient(app)
            resp = client.post("/features/feat-1/continuar")

        assert resp.status_code == 500
