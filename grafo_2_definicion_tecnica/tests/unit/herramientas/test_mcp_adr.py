"""Tests for grafo_2.herramientas.mcp_adr."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.herramientas.mcp_adr as mod


def _patch_tracer(t: MagicMock):
    return patch("grafo_2.herramientas.mcp_adr.get_tracer", return_value=t)


def _patch_mcp(m: AsyncMock):
    return patch("grafo_2.herramientas.mcp_adr.mcp_client.call_tool", m)


@pytest.fixture()
def span() -> MagicMock:
    s = MagicMock()
    s.__enter__ = MagicMock(return_value=s)
    s.__exit__ = MagicMock(return_value=False)
    return s


@pytest.fixture()
def tracer(span: MagicMock) -> MagicMock:
    t = MagicMock()
    t.start_as_current_span.return_value = span
    return t


class TestLeerAdrs:
    async def test_returns_list_result(self, tracer: MagicMock) -> None:
        adrs = [{"id": "adr-1"}, {"id": "adr-2"}]
        mock_call = AsyncMock(return_value=adrs)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_adrs("proj-1")
        assert result == adrs

    async def test_returns_list_from_dict_key(self, tracer: MagicMock) -> None:
        adrs = [{"id": "adr-1"}]
        mock_call = AsyncMock(return_value={"adrs": adrs})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_adrs("proj-1")
        assert result == adrs

    async def test_includes_feature_id_if_provided(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=[])
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.leer_adrs("proj-1", feature_id="feat-x")
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args.get("feature_id") == "feat-x"

    async def test_returns_empty_list_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_adrs("proj-1")
        assert result == []


class TestEscribirAdrFormal:
    async def test_returns_dict_and_increments_metric(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "adr-formal-1"})
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total") as mock_metric:
            result = await mod.escribir_adr_formal(
                proyecto_id="proj-1",
                feature_id="feat-x",
                capa="BACKEND",
                subagente="SUB_ARQUITECTO",
                titulo="ADR Test",
                contexto_adr="Contexto",
                alternativas=[{"opcion": "A"}, {"opcion": "B"}],
                decision_elegida="A",
                consecuencias="Cons",
            )
        assert result["id"] == "adr-formal-1"
        mock_metric.labels.assert_called_once_with(grafo="grafo_2", tipo_adr="FORMAL")

    async def test_passes_tipo_formal(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "x"})
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total"):
            await mod.escribir_adr_formal(
                "proj", "feat", "BACKEND", "SUB_ARQUITECTO",
                "T", "C", [{"opcion": "A"}, {"opcion": "B"}], "A", "Cons"
            )
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["tipo_adr"] == "FORMAL"

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total"):
            with pytest.raises(RuntimeError):
                await mod.escribir_adr_formal(
                    "proj", "feat", "BACKEND", "SUB_ARQUITECTO",
                    "T", "C", [], "A", "Cons"
                )


class TestEscribirAdrDecision:
    async def test_returns_dict_aprobado(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "adr-dec-1"})
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total"):
            result = await mod.escribir_adr_decision(
                "proj", "feat", "DATOS", "SUB_DATOS",
                "ADR Dec", "ctx", "decision", "consecuencias"
            )
        assert result["id"] == "adr-dec-1"

    async def test_passes_tipo_decision_implementacion(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "x"})
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total"):
            await mod.escribir_adr_decision(
                "proj", "feat", "DATOS", "SUB_DATOS", "T", "C", "D", "Cons"
            )
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["tipo_adr"] == "DECISION_IMPLEMENTACION"
        assert args["estado"] == "APROBADO"

    async def test_includes_alternativas_if_provided(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "x"})
        alternativas = [{"opcion": "A"}]
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total"):
            await mod.escribir_adr_decision(
                "proj", "feat", "DATOS", "SUB_DATOS", "T", "C", "D", "Cons",
                alternativas=alternativas
            )
        args = mock_call.call_args[1]["arguments"] if mock_call.call_args[1] else mock_call.call_args[0][1]
        assert args["alternativas"] == alternativas

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call), \
             patch("grafo_2.herramientas.mcp_adr.adrs_escritos_total"):
            with pytest.raises(RuntimeError):
                await mod.escribir_adr_decision(
                    "proj", "feat", "DATOS", "SUB_DATOS", "T", "C", "D", "Cons"
                )
