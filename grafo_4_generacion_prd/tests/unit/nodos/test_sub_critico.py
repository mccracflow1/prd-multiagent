"""Unit tests for grafo_4.nodos.sub_critico."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs):
    base = {
        "prd_id": "prd-1",
        "ronda_generacion": 1,
        "secciones_prd": {},
        "mapa_conflictos": {"detectados": [], "resueltos": []},
    }
    base.update(kwargs)
    return base


class TestSubCritico:
    @pytest.mark.asyncio
    async def test_stall_guard_forces_implementable(self):
        from grafo_4.nodos.sub_critico import sub_critico
        with (
            patch("grafo_4.nodos.sub_critico.settings") as mock_s,
            patch("grafo_4.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_4.nodos.sub_critico.subcritico_items_abiertos"),
        ):
            mock_s.max_rondas_generacion = 2
            mock_s.azure_openai_endpoint = ""
            mock_s.azure_openai_api_key = ""
            mock_s.azure_openai_deployment = "gpt-4o"
            mock_s.openai_api_version = "2024-12"
            mock_ws.broadcast = AsyncMock()
            result = await sub_critico(_estado(ronda_generacion=2))

        assert result["implementable"] is True
        assert result["secciones_problematicas"] == []

    @pytest.mark.asyncio
    async def test_happy_path_implementable(self):
        from grafo_4.nodos.sub_critico import sub_critico
        response = MagicMock()
        response.content = '{"implementable": true, "secciones_problematicas": [], "conflictos_sin_resolver": []}'
        with (
            patch("grafo_4.nodos.sub_critico.settings") as mock_s,
            patch("grafo_4.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_4.nodos.sub_critico.subcritico_items_abiertos"),
            patch("grafo_4.nodos.sub_critico.AzureChatOpenAI") as mock_llm_cls,
        ):
            mock_s.max_rondas_generacion = 4
            mock_s.azure_openai_endpoint = ""
            mock_s.azure_openai_api_key = ""
            mock_s.azure_openai_deployment = "gpt-4o"
            mock_s.openai_api_version = "2024-12"
            mock_ws.broadcast = AsyncMock()
            mock_llm_cls.return_value.ainvoke = AsyncMock(return_value=response)
            result = await sub_critico(_estado())

        assert result["implementable"] is True

    @pytest.mark.asyncio
    async def test_llm_error_returns_implementable(self):
        from grafo_4.nodos.sub_critico import sub_critico
        with (
            patch("grafo_4.nodos.sub_critico.settings") as mock_s,
            patch("grafo_4.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_4.nodos.sub_critico.subcritico_items_abiertos"),
            patch("grafo_4.nodos.sub_critico.AzureChatOpenAI") as mock_llm_cls,
        ):
            mock_s.max_rondas_generacion = 4
            mock_s.azure_openai_endpoint = ""
            mock_s.azure_openai_api_key = ""
            mock_s.azure_openai_deployment = "gpt-4o"
            mock_s.openai_api_version = "2024-12"
            mock_ws.broadcast = AsyncMock()
            mock_llm_cls.return_value.ainvoke = AsyncMock(side_effect=RuntimeError("llm fail"))
            result = await sub_critico(_estado())

        assert result["implementable"] is True
