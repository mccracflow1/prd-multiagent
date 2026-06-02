"""Tests for grafo_4.nodos.ejecutar_generacion_paralela."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock, AsyncMock


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _estado(extra: dict | None = None) -> dict:
    base = {
        "prd_id": "prd-gen-1",
        "feature_id": "feat-1",
        "ronda_generacion": 0,
        "workers_afectados": [],
        "secciones_prd": {},
        "hus_seleccionadas": [],
        "hus_todas": [],
        "prds_existentes": [],
    }
    if extra:
        base.update(extra)
    return base


def _mock_llm_response(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    return resp


def _build_llm_mock(mocker, content: str = "## Sección\nContenido"):
    """Returns a mock LLM instance whose ainvoke always succeeds."""
    llm_instance = MagicMock()
    llm_instance.ainvoke = AsyncMock(return_value=_mock_llm_response(content))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.AzureChatOpenAI", return_value=llm_instance)
    return llm_instance


# ---------------------------------------------------------------------------
# Happy path — all workers run
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_happy_path(mocker):
    """All workers succeed → secciones_nuevas has 9 workers, ronda incremented."""
    _build_llm_mock(mocker, "## Sección\nContenido")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    from grafo_4.prompts.agentes import TODOS_LOS_WORKERS

    result = await ejecutar_generacion_paralela(_estado())

    assert result["ronda_generacion"] == 1
    secciones = result["_secciones_nuevas"]
    assert len(secciones) == len(TODOS_LOS_WORKERS)
    for worker in TODOS_LOS_WORKERS:
        assert worker in secciones


@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_incrementa_ronda(mocker):
    """ronda_generacion is incremented from existing state value."""
    _build_llm_mock(mocker)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(_estado({"ronda_generacion": 3}))

    assert result["ronda_generacion"] == 4


@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_returns_mapa_conflictos(mocker):
    """Result contains _mapa_conflictos_crudo from Sub Consistencia."""
    import json

    mapa = {"detectados": [{"desc": "conflict"}], "resueltos": []}
    llm_instance = MagicMock()

    call_count = 0

    async def side_effect(messages):
        nonlocal call_count
        call_count += 1
        # Last call is Sub Consistencia → return JSON
        if call_count > 9:
            return _mock_llm_response(json.dumps(mapa))
        return _mock_llm_response("## Sección")

    llm_instance.ainvoke = side_effect
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.AzureChatOpenAI", return_value=llm_instance)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(_estado())

    assert "_mapa_conflictos_crudo" in result


# ---------------------------------------------------------------------------
# workers_afectados filtering
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_con_workers_afectados(mocker):
    """When workers_afectados is set, only those workers run."""
    _build_llm_mock(mocker)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(
        _estado({"workers_afectados": ["SUB_BACKEND", "SUB_QA"]})
    )

    secciones = result["_secciones_nuevas"]
    assert "SUB_BACKEND" in secciones
    assert "SUB_QA" in secciones
    # Other workers should NOT be present
    assert "SUB_FRONTEND" not in secciones


@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_invalidos_descartados(mocker):
    """Invalid worker names in workers_afectados are discarded."""
    _build_llm_mock(mocker)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    from grafo_4.prompts.agentes import TODOS_LOS_WORKERS

    # All invalid → should fall back to TODOS_LOS_WORKERS
    result = await ejecutar_generacion_paralela(
        _estado({"workers_afectados": ["WORKER_INVENTADO", "OTRO_FALSO"]})
    )

    secciones = result["_secciones_nuevas"]
    assert len(secciones) == len(TODOS_LOS_WORKERS)


@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_mezcla_validos_invalidos(mocker):
    """Mix of valid and invalid workers → only valid ones run."""
    _build_llm_mock(mocker)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(
        _estado({"workers_afectados": ["SUB_BACKEND", "WORKER_FALSO"]})
    )

    secciones = result["_secciones_nuevas"]
    assert "SUB_BACKEND" in secciones
    assert "WORKER_FALSO" not in secciones


# ---------------------------------------------------------------------------
# WS broadcasts
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_broadcasts_ronda_iniciada(mocker):
    """RONDA_INICIADA event is broadcast at start."""
    from grafo_4.transporte.evento_ws import TipoEventoWS

    _build_llm_mock(mocker)
    mock_broadcast = AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", mock_broadcast)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    await ejecutar_generacion_paralela(_estado())

    # First broadcast should be RONDA_INICIADA
    first_evento = mock_broadcast.call_args_list[0][0][1]
    assert first_evento.tipo_evento == TipoEventoWS.RONDA_INICIADA


@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_broadcasts_worker_completado(mocker):
    """WORKER_COMPLETADO events are broadcast for each successful worker."""
    from grafo_4.transporte.evento_ws import TipoEventoWS
    from grafo_4.prompts.agentes import TODOS_LOS_WORKERS

    _build_llm_mock(mocker)
    mock_broadcast = AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", mock_broadcast)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    await ejecutar_generacion_paralela(_estado())

    completado_calls = [
        c for c in mock_broadcast.call_args_list
        if c[0][1].tipo_evento == TipoEventoWS.WORKER_COMPLETADO
    ]
    assert len(completado_calls) == len(TODOS_LOS_WORKERS)


# ---------------------------------------------------------------------------
# Worker exception handling
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ejecutar_generacion_paralela_worker_error_fallback(mocker):
    """If a worker LLM call raises, result contains error comment for that worker."""
    llm_instance = MagicMock()
    llm_instance.ainvoke = AsyncMock(side_effect=RuntimeError("LLM down"))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.AzureChatOpenAI", return_value=llm_instance)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(
        _estado({"workers_afectados": ["SUB_BACKEND"]})
    )

    secciones = result["_secciones_nuevas"]
    assert "SUB_BACKEND" in secciones
    assert "ERROR" in secciones["SUB_BACKEND"]


# ---------------------------------------------------------------------------
# Sub Consistencia — JSON extraction
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_sub_consistencia_extrae_json_con_backticks(mocker):
    """Sub Consistencia result is parsed even when wrapped in ```json ... ```."""
    import json

    mapa = {"detectados": [{"desc": "conflict"}], "resueltos": []}

    call_count = 0

    async def side_effect(messages):
        nonlocal call_count
        call_count += 1
        if call_count > 9:
            return _mock_llm_response(f"```json\n{json.dumps(mapa)}\n```")
        return _mock_llm_response("## OK")

    llm_instance = MagicMock()
    llm_instance.ainvoke = side_effect
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.AzureChatOpenAI", return_value=llm_instance)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(_estado())

    mapa_result = result["_mapa_conflictos_crudo"]
    assert isinstance(mapa_result, dict)


@pytest.mark.asyncio
async def test_sub_consistencia_fallback_on_invalid_json(mocker):
    """Sub Consistencia returns empty map when LLM response is not valid JSON."""
    call_count = 0

    async def side_effect(messages):
        nonlocal call_count
        call_count += 1
        if call_count > 9:
            return _mock_llm_response("esto no es json")
        return _mock_llm_response("## OK")

    llm_instance = MagicMock()
    llm_instance.ainvoke = side_effect
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.AzureChatOpenAI", return_value=llm_instance)
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.ws_manager.broadcast", AsyncMock(return_value=None))
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_rondas_total")
    mocker.patch("grafo_4.nodos.ejecutar_generacion_paralela.generacion_workers_ejecutados_total")

    from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
    result = await ejecutar_generacion_paralela(_estado())

    mapa = result["_mapa_conflictos_crudo"]
    assert mapa == {"detectados": [], "resueltos": []}


# ---------------------------------------------------------------------------
# _build_resumen_prds_existentes unit tests
# ---------------------------------------------------------------------------

def test_build_resumen_prds_existentes_vacio():
    """Empty list → 'No hay PRDs anteriores'."""
    from grafo_4.nodos.ejecutar_generacion_paralela import _build_resumen_prds_existentes
    result = _build_resumen_prds_existentes([])
    assert "No hay PRDs anteriores" in result


def test_build_resumen_prds_existentes_con_datos():
    """PRDs list → each PRD has title, id, hu_ids."""
    from grafo_4.nodos.ejecutar_generacion_paralela import _build_resumen_prds_existentes
    prds = [
        {"id": "prd-01", "titulo": "PRD Login", "hu_ids": ["HU-1"], "contenido_markdown": "x" * 1000},
    ]
    result = _build_resumen_prds_existentes(prds)
    assert "prd-01" in result
    assert "PRD Login" in result
    assert "HU-1" in result
    # Content should be truncated
    assert "truncado" in result


def test_build_resumen_prds_existentes_trunca_contenido():
    """Content longer than 800 chars is truncated."""
    from grafo_4.nodos.ejecutar_generacion_paralela import _build_resumen_prds_existentes
    prds = [{"id": "p1", "titulo": "T", "hu_ids": [], "contenido_markdown": "A" * 1500}]
    result = _build_resumen_prds_existentes(prds)
    # Should contain truncation notice
    assert "truncado" in result


# ---------------------------------------------------------------------------
# _build_contexto_compartido unit tests
# ---------------------------------------------------------------------------

def test_build_contexto_compartido_minimal():
    """Minimal state → returns string with context header."""
    from grafo_4.nodos.ejecutar_generacion_paralela import _build_contexto_compartido
    estado = {
        "hus_seleccionadas": [],
        "gi_borrador": None,
        "gi_final": None,
        "plan_desarrollo": None,
        "adrs_contexto": [],
        "prds_existentes": [],
        "comentarios_lt": {},
        "notas_reconstruir": None,
    }
    result = _build_contexto_compartido(estado)
    assert "CONTEXTO PARA GENERACIÓN" in result


def test_build_contexto_compartido_incluye_notas_reconstruir():
    """notas_reconstruir appear in the shared context block."""
    from grafo_4.nodos.ejecutar_generacion_paralela import _build_contexto_compartido
    estado = {
        "hus_seleccionadas": [],
        "gi_borrador": None,
        "gi_final": None,
        "plan_desarrollo": None,
        "adrs_contexto": [],
        "prds_existentes": [],
        "comentarios_lt": {},
        "notas_reconstruir": "Re-hacer todo desde cero",
    }
    result = _build_contexto_compartido(estado)
    assert "Re-hacer todo desde cero" in result


def test_build_contexto_compartido_incluye_comentarios_lt():
    """comentarios_lt appear in the shared context block."""
    from grafo_4.nodos.ejecutar_generacion_paralela import _build_contexto_compartido
    estado = {
        "hus_seleccionadas": [],
        "gi_borrador": None,
        "gi_final": None,
        "plan_desarrollo": None,
        "adrs_contexto": [],
        "prds_existentes": [],
        "comentarios_lt": {"Backend": "revisar autenticación"},
        "notas_reconstruir": None,
    }
    result = _build_contexto_compartido(estado)
    assert "revisar autenticación" in result
