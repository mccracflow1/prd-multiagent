"""Unit tests for grafo_0.routers.lanzar."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from grafo_0.routers.lanzar import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)

_VALID_UUID = "12345678-1234-1234-1234-123456789012"

_VALID_BODY = {
    "titulo_idea": "Mi feature",
    "descripcion_idea": "Descripción detallada de la idea de software.",
    "proyecto_id": _VALID_UUID,
    "lt_responsable_id": _VALID_UUID,
}


def test_lanzar_returns_202_lanzado():
    mock_task = MagicMock()
    with patch("grafo_0.servicios.lanzador.lanzar_grafo_0", return_value=mock_task) as mock_launch:
        resp = client.post(f"/features/feat-abc/lanzar", json=_VALID_BODY)

    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "LANZADO"
    assert data["feature_id"] == "feat-abc"
    mock_launch.assert_called_once_with(
        feature_id="feat-abc",
        titulo_idea="Mi feature",
        descripcion_idea="Descripción detallada de la idea de software.",
        proyecto_id=_VALID_UUID,
        lt_responsable_id=_VALID_UUID,
    )


def test_lanzar_missing_titulo_returns_422():
    body = {**_VALID_BODY}
    body.pop("titulo_idea")
    resp = client.post("/features/feat-abc/lanzar", json=body)
    assert resp.status_code == 422


def test_lanzar_missing_descripcion_returns_422():
    body = {**_VALID_BODY}
    body.pop("descripcion_idea")
    resp = client.post("/features/feat-abc/lanzar", json=body)
    assert resp.status_code == 422


def test_lanzar_proyecto_id_too_short_returns_422():
    body = {**_VALID_BODY, "proyecto_id": "short"}
    resp = client.post("/features/feat-abc/lanzar", json=body)
    assert resp.status_code == 422


def test_lanzar_lt_id_too_short_returns_422():
    body = {**_VALID_BODY, "lt_responsable_id": "short"}
    resp = client.post("/features/feat-abc/lanzar", json=body)
    assert resp.status_code == 422


def test_lanzar_titulo_empty_string_returns_422():
    body = {**_VALID_BODY, "titulo_idea": ""}
    resp = client.post("/features/feat-abc/lanzar", json=body)
    assert resp.status_code == 422


def test_lanzar_response_includes_mensaje():
    with patch("grafo_0.servicios.lanzador.lanzar_grafo_0", return_value=MagicMock()):
        resp = client.post("/features/any-feat/lanzar", json=_VALID_BODY)
    assert "Grafo 0 lanzado" in resp.json()["mensaje"]
