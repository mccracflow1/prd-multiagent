"""Tests for grafo_2.herramientas.mcp_sesion."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import grafo_2.herramientas.mcp_sesion as mod


def _patch_tracer(mock_tracer: MagicMock):
    return patch("grafo_2.herramientas.mcp_sesion.get_tracer", return_value=mock_tracer)


def _patch_mcp(mock_call: AsyncMock):
    return patch("grafo_2.herramientas.mcp_sesion.mcp_client.call_tool", mock_call)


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


class TestCrearSesionTecnica:
    async def test_returns_sesion_id(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "sesion-123"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.crear_sesion_tecnica("feat-abc")
        assert result == "sesion-123"
        mock_call.assert_awaited_once_with(
            tool_name="sesion_crear", arguments={"feature_id": "feat-abc", "grafo_id": "GRAFO_2"}
        )

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("MCP down"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.crear_sesion_tecnica("feat-abc")


class TestEscribirTandaTecnica:
    async def test_returns_tanda_id(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "tanda-999"})
        preguntas = [
            {"id": "q1", "worker": "SUB_ARQUITECTO", "texto": "Pregunta 1"},
            {"id": "q2", "worker": "SUB_DATOS", "texto": "Pregunta 2"},
        ]
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.escribir_tanda_tecnica("feat-x", "sesion-1", 2, preguntas)
        assert result == "tanda-999"

    async def test_groups_preguntas_por_worker(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "tanda-1"})
        preguntas = [
            {"id": "q1", "worker": "SUB_ARQUITECTO", "texto": "p1"},
            {"id": "q2", "worker": "SUB_ARQUITECTO", "texto": "p2"},
            {"id": "q3", "worker": "SUB_DATOS", "texto": "p3"},
        ]
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.escribir_tanda_tecnica("feat", "sesion", 1, preguntas)

        call_args = mock_call.call_args[1]["arguments"]["preguntas_por_worker"]
        assert len(call_args["SUB_ARQUITECTO"]) == 2
        assert len(call_args["SUB_DATOS"]) == 1

    async def test_uses_sub_critico_as_default_worker(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "tanda-1"})
        preguntas = [{"id": "q1", "texto": "sin worker"}]  # no "worker" key
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.escribir_tanda_tecnica("feat", "sesion", 1, preguntas)

        call_args = mock_call.call_args[1]["arguments"]["preguntas_por_worker"]
        assert "SUB_CRITICO" in call_args


class TestLeerSesionTecnica:
    async def test_returns_dict_on_success(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "s-1", "feature_id": "feat-x"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_sesion_tecnica("feat-x")
        assert result == {"id": "s-1", "feature_id": "feat-x"}

    async def test_returns_none_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_sesion_tecnica("feat-x")
        assert result is None


class TestLeerTandasTecnicas:
    async def test_returns_list(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=[{"id": "t1"}, {"id": "t2"}])
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_tandas_tecnicas("sesion-1")
        assert len(result) == 2

    async def test_returns_empty_if_not_list(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value=None)
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_tandas_tecnicas("sesion-1")
        assert result == []

    async def test_returns_empty_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_tandas_tecnicas("sesion-1")
        assert result == []


class TestLeerRespuestaTanda:
    async def test_returns_dict(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "r-1"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_respuesta_tanda("tanda-1")
        assert result == {"id": "r-1"}

    async def test_returns_none_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.leer_respuesta_tanda("tanda-1")
        assert result is None


class TestRegistrarRespuestaLT:
    async def test_returns_respuesta_id(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "resp-1"})
        preguntas = [{"id": "q1"}, {"id": "q2"}]
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.registrar_respuesta_lt("tanda-1", "actor-1", "texto libre", preguntas)
        assert result == "resp-1"

    async def test_uses_general_key_if_no_preguntas(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "resp-1"})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.registrar_respuesta_lt("tanda-1", "actor-1", "texto", [])
        call_args = mock_call.call_args[1]["arguments"]["respuestas"]
        assert "general" in call_args

    async def test_returns_none_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            result = await mod.registrar_respuesta_lt("t", "a", "texto", [])
        assert result is None


class TestUpsertPlanActivacionTecnico:
    async def test_calls_contexto_upsert(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"id": "ctx-1"})
        plan = [{"worker": "SUB_ARQUITECTO", "estado": "ACTIVO"}]
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.upsert_plan_activacion_tecnico("feat-x", plan)
        mock_call.assert_awaited_once()
        args = mock_call.call_args[1]["arguments"]
        assert args["contenido"]["plan_activacion"] == plan

    async def test_raises_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            with pytest.raises(RuntimeError):
                await mod.upsert_plan_activacion_tecnico("feat-x", [])


class TestActualizarAportesTanda:
    async def test_calls_tanda_actualizar_aportes(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"ok": True})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.actualizar_aportes_tanda("tanda-1", {"workers": []})
        mock_call.assert_awaited_once()

    async def test_silent_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            # Must not raise
            await mod.actualizar_aportes_tanda("tanda-1", {})


class TestRegistrarCierreSesion:
    async def test_calls_sesion_registrar_cierre(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(return_value={"ok": True})
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.registrar_cierre_sesion("sesion-1", {"completitud": True})
        mock_call.assert_awaited_once()

    async def test_silent_on_error(self, tracer: MagicMock) -> None:
        mock_call = AsyncMock(side_effect=RuntimeError("fail"))
        with _patch_tracer(tracer), _patch_mcp(mock_call):
            await mod.registrar_cierre_sesion("sesion-1", {})
