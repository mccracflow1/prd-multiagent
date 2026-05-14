"""Unit tests for grafo_1.routers.lanzar."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from grafo_1.app import app


FEATURE_ID = "feat-lanzar"


def _client():
    return TestClient(app, raise_server_exceptions=False)


class TestLanzarRouter:
    def test_accepted_without_token_when_token_empty(self):
        """When service_token is empty string, any token (including missing) is accepted."""
        with (
            patch("grafo_1.routers.lanzar.get_settings") as mock_cfg,
            patch("grafo_1.routers.lanzar._ejecutar_grafo", new_callable=AsyncMock),
        ):
            mock_cfg.return_value.service_token = ""
            client = _client()
            resp = client.post(
                f"/features/{FEATURE_ID}/lanzar",
                json={"feature_id": FEATURE_ID, "proyecto_id": "proj-1"},
            )

        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "ACEPTADO"
        assert data["feature_id"] == FEATURE_ID

    def test_rejected_with_wrong_token(self):
        with patch("grafo_1.routers.lanzar.get_settings") as mock_cfg:
            mock_cfg.return_value.service_token = "secret-token"
            client = _client()
            resp = client.post(
                f"/features/{FEATURE_ID}/lanzar",
                json={"feature_id": FEATURE_ID},
                headers={"X-Service-Token": "wrong-token"},
            )

        assert resp.status_code == 401

    def test_accepted_with_correct_token(self):
        with (
            patch("grafo_1.routers.lanzar.get_settings") as mock_cfg,
            patch("grafo_1.routers.lanzar._ejecutar_grafo", new_callable=AsyncMock),
        ):
            mock_cfg.return_value.service_token = "secret-token"
            client = _client()
            resp = client.post(
                f"/features/{FEATURE_ID}/lanzar",
                json={"feature_id": FEATURE_ID},
                headers={"X-Service-Token": "secret-token"},
            )

        assert resp.status_code == 202
        assert resp.json()["status"] == "ACEPTADO"
