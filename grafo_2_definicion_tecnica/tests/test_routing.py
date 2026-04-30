"""test_routing.py — Tests de las funciones de routing del Grafo 2."""
import pytest
from unittest.mock import AsyncMock, patch

from grafo_2.estado import estado_inicial
from grafo_2.nodos.sub_critico import routing_sub_critico
from grafo_2.nodos.revisar_gi_final import routing_revisar_gi_final


# ---------------------------------------------------------------------------
# routing_sub_critico
# ---------------------------------------------------------------------------

def test_routing_sub_critico_limite_rondas():
    """Con ronda >= max_rondas_total debe ir a consolidar_gi_final."""
    estado = estado_inicial("feat-1", "proj-1")
    estado["ronda_actual"] = 6
    estado["completitud_alcanzada"] = False
    estado["items_abiertos"] = ["item pendiente"]

    # Patch settings para max_rondas_total=6
    from grafo_2 import config as cfg_mod
    class FakeSettings:
        max_rondas_total = 6
        max_rondas_sin_progreso = 3
        min_rondas_antes_cierre = 2

    with patch.object(cfg_mod, "get_settings", return_value=FakeSettings()):
        resultado = routing_sub_critico(estado)

    assert resultado == "consolidar_gi_final"


def test_routing_sub_critico_completitud():
    """Con completitud alcanzada y rondas suficientes → consolidar_gi_final."""
    estado = estado_inicial("feat-2", "proj-1")
    estado["ronda_actual"] = 3
    estado["completitud_alcanzada"] = True
    estado["items_abiertos"] = []

    from grafo_2 import config as cfg_mod
    class FakeSettings:
        max_rondas_total = 6
        max_rondas_sin_progreso = 3
        min_rondas_antes_cierre = 2

    with patch.object(cfg_mod, "get_settings", return_value=FakeSettings()):
        resultado = routing_sub_critico(estado)

    assert resultado == "consolidar_gi_final"


def test_routing_sub_critico_preguntas_lt():
    """Con preguntas al LT en aportes_ronda y sin completitud → persistir_tanda."""
    estado = estado_inicial("feat-3", "proj-1")
    estado["ronda_actual"] = 2
    estado["completitud_alcanzada"] = False
    estado["items_abiertos"] = ["NFR sin valor numérico"]
    # Sub Crítico pone preguntas en aportes_ronda con la clave canónica
    estado["aportes_ronda"] = [{"sub_critico_preguntas_lt": [{"texto": "¿Cuál es el SLA?"}]}]

    from grafo_2 import config as cfg_mod
    class FakeSettings:
        max_rondas_total = 6
        max_rondas_sin_progreso = 3
        min_rondas_antes_cierre = 2

    with patch.object(cfg_mod, "get_settings", return_value=FakeSettings()):
        resultado = routing_sub_critico(estado)

    assert resultado == "persistir_tanda"


def test_routing_sub_critico_loop():
    """Sin completitud, sin preguntas y sin límite → ejecutar_workers_paralelo."""
    estado = estado_inicial("feat-4", "proj-1")
    estado["ronda_actual"] = 1
    estado["completitud_alcanzada"] = False
    estado["items_abiertos"] = ["componente sin responsabilidad"]
    estado["aportes_ronda"] = []  # sin preguntas LT

    from grafo_2 import config as cfg_mod
    class FakeSettings:
        max_rondas_total = 6
        max_rondas_sin_progreso = 3
        min_rondas_antes_cierre = 2

    with patch.object(cfg_mod, "get_settings", return_value=FakeSettings()):
        resultado = routing_sub_critico(estado)

    assert resultado == "ejecutar_workers_paralelo"


# ---------------------------------------------------------------------------
# routing_revisar_gi_final
# ---------------------------------------------------------------------------

def test_routing_revisar_gi_final_confirmar_cierre():
    estado = estado_inicial("feat-5", "proj-1")
    estado["lt_conforme"] = True
    estado["lt_solicito_ajustes"] = False
    estado["respuesta_lt"] = {"tipo": "CONFIRMAR_CIERRE"}

    resultado = routing_revisar_gi_final(estado)
    assert resultado == "señalizar_gi_final_pendiente"


def test_routing_revisar_gi_final_solicitar_ajustes():
    estado = estado_inicial("feat-6", "proj-1")
    estado["lt_conforme"] = False
    estado["lt_solicito_ajustes"] = True
    estado["respuesta_lt"] = {"tipo": "SOLICITAR_AJUSTES"}

    resultado = routing_revisar_gi_final(estado)
    assert resultado == "consolidar_gi_final"


def test_routing_revisar_gi_final_respuesta_tanda():
    estado = estado_inicial("feat-7", "proj-1")
    estado["lt_conforme"] = False
    estado["lt_solicito_ajustes"] = False
    estado["respuesta_lt"] = {"tipo": "RESPUESTA_TANDA", "respuestas": []}

    resultado = routing_revisar_gi_final(estado)
    assert resultado == "ejecutar_workers_paralelo"
