"""Unit tests for grafo_3.nodos.leer_contexto_inicial."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(feature_id: str = "feat-1") -> dict:
    return {"feature_id": feature_id}


class TestLeerContextoInicial:
    @pytest.mark.asyncio
    async def test_happy_path_with_both_gis(self):
        gi_final_wrapper = {"contenido": {"titulo": "GI Final"}}
        gi_borrador_wrapper = {"contenido": {"casosDeUso": []}}

        with (
            patch("grafo_3.nodos.leer_contexto_inicial.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_final", new_callable=AsyncMock, return_value=gi_final_wrapper),
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_borrador", new_callable=AsyncMock, return_value=gi_borrador_wrapper),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_contexto_inicial import leer_contexto_inicial
            result = await leer_contexto_inicial(_estado())

        assert result["gi_final"] == {"titulo": "GI Final"}
        assert result["gi_borrador"] == {"casosDeUso": []}
        assert result["fase_actual"] == "INICIANDO"

    @pytest.mark.asyncio
    async def test_extracts_contenido_from_wrapper(self):
        gi_final_wrapper = {"contenido": {"key": "value"}}
        gi_borrador_wrapper = None

        with (
            patch("grafo_3.nodos.leer_contexto_inicial.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_final", new_callable=AsyncMock, return_value=gi_final_wrapper),
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_borrador", new_callable=AsyncMock, return_value=gi_borrador_wrapper),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_contexto_inicial import leer_contexto_inicial
            result = await leer_contexto_inicial(_estado())

        assert result["gi_final"] == {"key": "value"}
        assert result["gi_borrador"] is None

    @pytest.mark.asyncio
    async def test_returns_error_when_gi_final_missing(self):
        with (
            patch("grafo_3.nodos.leer_contexto_inicial.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_final", new_callable=AsyncMock, return_value=None),
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_borrador", new_callable=AsyncMock, return_value=None),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_contexto_inicial import leer_contexto_inicial
            result = await leer_contexto_inicial(_estado())

        assert result["fase_actual"] == "ERROR"
        assert "GI Final" in result["error_mensaje"]

    @pytest.mark.asyncio
    async def test_broadcasts_grafo_iniciado_event(self):
        gi_final_wrapper = {"contenido": {}}
        with (
            patch("grafo_3.nodos.leer_contexto_inicial.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_final", new_callable=AsyncMock, return_value=gi_final_wrapper),
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_borrador", new_callable=AsyncMock, return_value=None),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_contexto_inicial import leer_contexto_inicial
            await leer_contexto_inicial(_estado())

        assert mock_ws.broadcast.call_count >= 2

    @pytest.mark.asyncio
    async def test_passthrough_gi_when_no_contenido_key(self):
        """When wrapper is a plain dict without 'contenido', use it directly."""
        gi_raw = {"titulo": "directo"}
        with (
            patch("grafo_3.nodos.leer_contexto_inicial.ws_manager") as mock_ws,
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_final", new_callable=AsyncMock, return_value=gi_raw),
            patch("grafo_3.nodos.leer_contexto_inicial.leer_gi_borrador", new_callable=AsyncMock, return_value=None),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.leer_contexto_inicial import leer_contexto_inicial
            result = await leer_contexto_inicial(_estado())

        assert result["gi_final"] == {"titulo": "directo"}
