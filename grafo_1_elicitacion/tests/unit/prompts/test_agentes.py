"""Unit tests for grafo_1.prompts.agentes."""
from __future__ import annotations

import pytest


def test_all_prompts_importable():
    from grafo_1.prompts.agentes import (
        CONSOLIDAR_GI_SYSTEM,
        EVALUAR_ALCANCE_SYSTEM,
        ORQUESTADOR_SYSTEM,
        SUB_CONTEXTO_SYSTEM,
        SUB_CRITICO_SYSTEM,
        SUB_DATOS_SYSTEM,
        SUB_FUNCIONAL_SYSTEM,
        SUB_IMPACTO_SYSTEM,
        SUB_LEGAL_SYSTEM,
        SUB_LT_SYSTEM,
        SUB_PO_SYSTEM,
        SUB_UX_SYSTEM,
    )


def test_prompts_are_non_empty_strings():
    from grafo_1.prompts.agentes import (
        CONSOLIDAR_GI_SYSTEM,
        EVALUAR_ALCANCE_SYSTEM,
        SUB_CRITICO_SYSTEM,
        SUB_FUNCIONAL_SYSTEM,
    )
    for p in [CONSOLIDAR_GI_SYSTEM, EVALUAR_ALCANCE_SYSTEM, SUB_CRITICO_SYSTEM, SUB_FUNCIONAL_SYSTEM]:
        assert isinstance(p, str)
        assert len(p) > 50
