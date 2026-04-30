"""test_estado.py — Tests unitarios del estado inicial del Grafo 2."""
from grafo_2.estado import estado_inicial


def test_estado_inicial_defaults():
    estado = estado_inicial("feat-abc", "proj-xyz")

    assert estado["feature_id"] == "feat-abc"
    assert estado["proyecto_id"] == "proj-xyz"
    assert estado["fase_actual"] == "INICIANDO"
    assert estado["ronda_actual"] == 0
    assert estado["gi_borrador"] is None
    assert estado["workers_activos"] == []
    assert estado["items_abiertos"] == []
    assert estado["adrs_escritos"] == []
    assert estado["completitud_alcanzada"] is False
    assert estado["gi_final_pendiente"] is False
    assert estado["lt_conforme"] is False


def test_estado_inicial_sin_proyecto():
    estado = estado_inicial("feat-123")
    assert estado["proyecto_id"] == ""
    assert estado["feature_id"] == "feat-123"
