"""Unit tests for grafo_0.nodos.leer_contexto."""
from __future__ import annotations

import pytest

from grafo_0.nodos.leer_contexto import leer_contexto


@pytest.mark.asyncio
async def test_leer_contexto_returns_all_fields():
    estado = {
        "feature_id": "feat-1",
        "titulo_idea": "Mi idea",
        "descripcion_idea": "Descripción detallada",
        "proyecto_id": "proj-uuid",
        "lt_responsable_id": "lt-uuid",
    }
    result = await leer_contexto(estado)

    assert result["titulo_idea"] == "Mi idea"
    assert result["descripcion_idea"] == "Descripción detallada"
    assert result["proyecto_id"] == "proj-uuid"
    assert result["lt_responsable_id"] == "lt-uuid"


@pytest.mark.asyncio
async def test_leer_contexto_defaults_to_empty_strings():
    estado = {"feature_id": "feat-1"}
    result = await leer_contexto(estado)

    assert result["titulo_idea"] == ""
    assert result["descripcion_idea"] == ""
    assert result["proyecto_id"] == ""
    assert result["lt_responsable_id"] == ""


@pytest.mark.asyncio
async def test_leer_contexto_returns_only_expected_keys():
    estado = {"feature_id": "feat-1", "titulo_idea": "T", "descripcion_idea": "D"}
    result = await leer_contexto(estado)

    assert set(result.keys()) == {
        "titulo_idea",
        "descripcion_idea",
        "proyecto_id",
        "lt_responsable_id",
    }
