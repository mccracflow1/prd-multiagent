"""Tests for grafo_0.prompts.orquestador — prompt helpers."""
from __future__ import annotations

import pytest

from grafo_0.prompts.orquestador import (
    SYSTEM_PROMPT_FASE_0,
    SYSTEM_PROMPT_FASE_1,
    cuerpo_artefacto,
    proyectar_adrs,
)


class TestProyectarAdrs:
    def test_empty_list(self):
        assert proyectar_adrs([]) == []

    def test_keeps_relevant_fields(self):
        adrs = [
            {
                "titulo": "ADR-001",
                "decisionElegida": "Usar PostgreSQL",
                "consecuencias": "Mayor consistencia",
                "estado": "APROBADO",
                "capa": "datos",
                "id": "uuid-irrelevante",
                "feature_id": "feat-1",
                "alternativas": ["MySQL", "SQLite"],
            }
        ]
        result = proyectar_adrs(adrs)
        assert len(result) == 1
        assert "titulo" in result[0]
        assert "decisionElegida" in result[0]
        assert "id" not in result[0]
        assert "feature_id" not in result[0]
        assert "alternativas" not in result[0]

    def test_multiple_adrs(self):
        adrs = [
            {"titulo": "A1", "estado": "APROBADO", "extra": "x"},
            {"titulo": "A2", "estado": "VIGENTE", "otro": "y"},
        ]
        result = proyectar_adrs(adrs)
        assert len(result) == 2
        assert "extra" not in result[0]
        assert "otro" not in result[1]


class TestCuerpoArtefacto:
    def test_removes_meta_fields(self):
        artefacto = {
            "tipo_artefacto": "SE_DIAG",
            "feature_id": "f1",
            "version": 3,
            "evaluacionAlcance": {"tipo": "FEATURE"},
            "vaciosDetectados": [],
        }
        result = cuerpo_artefacto(artefacto)
        assert "tipo_artefacto" not in result
        assert "feature_id" not in result
        assert "version" not in result
        assert "evaluacionAlcance" in result
        assert "vaciosDetectados" in result

    def test_empty_artefacto(self):
        assert cuerpo_artefacto({}) == {}

    def test_artefacto_only_meta(self):
        artefacto = {"tipo_artefacto": "SE_DIAG", "feature_id": "f1", "version": 1}
        assert cuerpo_artefacto(artefacto) == {}


class TestSystemPrompts:
    def test_fase0_not_empty(self):
        assert len(SYSTEM_PROMPT_FASE_0) > 100

    def test_fase0_mentions_se_diag(self):
        assert "SE_DIAG" in SYSTEM_PROMPT_FASE_0

    def test_fase1_not_empty(self):
        assert len(SYSTEM_PROMPT_FASE_1) > 100

    def test_fase1_mentions_se_comp(self):
        assert "SE_COMP" in SYSTEM_PROMPT_FASE_1
