"""Tests for grafo_2.routers.lanzar."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

import grafo_2.routers.lanzar as _mod
from grafo_2.schemas import LanzarGrafo2Request


def _body(proyecto_id: str = "proj-1", repo_url: str | None = None) -> LanzarGrafo2Request:
    return LanzarGrafo2Request(feature_id="feat-1", proyecto_id=proyecto_id, repo_url=repo_url)


class TestLanzarGrafo:
    async def test_returns_lanzado_on_success(self) -> None:
        mock_task = MagicMock()
        with patch.object(_mod, "lanzar_grafo_2", return_value=mock_task):
            resp = await _mod.lanzar_grafo("feat-1", _body())
        assert resp.status == "LANZADO"
        assert resp.feature_id == "feat-1"

    async def test_raises_http_500_on_error(self) -> None:
        with patch.object(_mod, "lanzar_grafo_2", side_effect=RuntimeError("no graph")):
            with pytest.raises(HTTPException) as exc_info:
                await _mod.lanzar_grafo("feat-err", _body())
        assert exc_info.value.status_code == 500

    async def test_passes_repo_url_to_lanzar(self) -> None:
        mock_task = MagicMock()
        captured = {}

        def _capture(**kwargs):
            captured.update(kwargs)
            return mock_task

        with patch.object(_mod, "lanzar_grafo_2", side_effect=_capture):
            await _mod.lanzar_grafo("feat-2", _body(repo_url="https://github.com/x/y"))

        assert captured["repo_url"] == "https://github.com/x/y"
