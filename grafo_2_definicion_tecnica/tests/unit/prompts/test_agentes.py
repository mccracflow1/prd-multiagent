"""Tests for grafo_2.prompts.agentes — system prompt constants."""
from __future__ import annotations

from grafo_2.prompts import agentes


def test_all_constants_are_strings() -> None:
    """Todas las constantes de prompts son strings no vacíos."""
    constants = [
        agentes.PREGUNTAS_INICIALES_LT_SYSTEM,
        agentes.ORQUESTADOR_SYSTEM,
        agentes.SUB_ARQUITECTO_SYSTEM,
        agentes.SUB_FUNCIONAL_SYSTEM,
        agentes.SUB_DATOS_SYSTEM,
        agentes.SUB_INTEGRACIONES_SYSTEM,
        agentes.SUB_PERFORMANCE_SYSTEM,
        agentes.SUB_DEVOPS_SYSTEM,
        agentes.SUB_RIESGOS_SYSTEM,
        agentes.SUB_DEUDA_SYSTEM,
        agentes.SUB_CRITICO_SYSTEM,
        agentes.CONSOLIDAR_GI_FINAL_SYSTEM,
    ]
    for c in constants:
        assert isinstance(c, str)
        assert len(c) > 100, f"Prompt demasiado corto: {c[:40]!r}"


def test_worker_names_in_orquestador() -> None:
    """El prompt del orquestador menciona todos los workers."""
    for worker in (
        "SUB_ARQUITECTO",
        "SUB_FUNCIONAL",
        "SUB_DATOS",
        "SUB_INTEGRACIONES",
        "SUB_PERFORMANCE",
        "SUB_DEVOPS",
        "SUB_RIESGOS",
        "SUB_DEUDA",
    ):
        assert worker in agentes.ORQUESTADOR_SYSTEM


def test_sub_critico_mentions_completitud_total() -> None:
    assert "completitudTotal" in agentes.SUB_CRITICO_SYSTEM


def test_consolidar_gi_final_mentions_stack_rule() -> None:
    assert "STACK TECNOLÓGICO REAL" in agentes.CONSOLIDAR_GI_FINAL_SYSTEM


def test_sub_arquitecto_mentions_nfr_rule() -> None:
    assert "valor" in agentes.SUB_ARQUITECTO_SYSTEM


def test_preguntas_iniciales_mentions_lt() -> None:
    # "LT" is the ASCII-safe abbreviation used consistently across all prompts
    assert "LT" in agentes.PREGUNTAS_INICIALES_LT_SYSTEM
