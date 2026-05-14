"""Unit tests for grafo_3.prompts.agentes — system prompt constants."""
from __future__ import annotations

import pytest

import grafo_3.prompts.agentes as agentes


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

ALL_WORKER_SYSTEMS = [
    agentes.SUB_BACKEND_SYSTEM,
    agentes.SUB_FRONTEND_SYSTEM,
    agentes.SUB_DATOS_SYSTEM,
    agentes.SUB_INTEGRACIONES_SYSTEM,
    agentes.SUB_DEVOPS_SYSTEM,
    agentes.SUB_SEGURIDAD_SYSTEM,
]

ALL_CONSTANTS = {
    "SUB_PLANIFICADOR_SYSTEM": agentes.SUB_PLANIFICADOR_SYSTEM,
    "SUB_BACKEND_SYSTEM": agentes.SUB_BACKEND_SYSTEM,
    "SUB_FRONTEND_SYSTEM": agentes.SUB_FRONTEND_SYSTEM,
    "SUB_DATOS_SYSTEM": agentes.SUB_DATOS_SYSTEM,
    "SUB_INTEGRACIONES_SYSTEM": agentes.SUB_INTEGRACIONES_SYSTEM,
    "SUB_DEVOPS_SYSTEM": agentes.SUB_DEVOPS_SYSTEM,
    "SUB_SEGURIDAD_SYSTEM": agentes.SUB_SEGURIDAD_SYSTEM,
    "SUB_CRITICO_SYSTEM": agentes.SUB_CRITICO_SYSTEM,
}


# ---------------------------------------------------------------------------
# 1. Module-level exports exist and are non-empty strings
# ---------------------------------------------------------------------------

class TestConstantsExist:
    @pytest.mark.parametrize("name,value", list(ALL_CONSTANTS.items()))
    def test_is_string(self, name, value):
        assert isinstance(value, str), f"{name} must be a str"

    @pytest.mark.parametrize("name,value", list(ALL_CONSTANTS.items()))
    def test_is_non_empty(self, name, value):
        assert len(value.strip()) > 0, f"{name} must not be blank"


# ---------------------------------------------------------------------------
# 2. _WORKER_JSON_SCHEMA is embedded in every worker prompt
# ---------------------------------------------------------------------------

class TestWorkerJsonSchemaEmbedded:
    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_json_schema_sentinel(self, prompt):
        """Every worker system prompt must contain the shared JSON schema block."""
        assert "Produce este JSON exacto" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_historias_key(self, prompt):
        assert '"historias"' in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_criterios_key(self, prompt):
        assert '"criterios"' in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_story_points(self, prompt):
        assert "story_points" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_fibonacci_hint(self, prompt):
        assert "Fibonacci" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_three_mandatory_criteria(self, prompt):
        assert "EXITOSO" in prompt
        assert "ERROR" in prompt
        assert "REGLA_NEGOCIO" in prompt


# ---------------------------------------------------------------------------
# 3. SUB_PLANIFICADOR_SYSTEM specifics
# ---------------------------------------------------------------------------

class TestSubPlanificadorSystem:
    def test_lists_all_six_workers(self):
        p = agentes.SUB_PLANIFICADOR_SYSTEM
        for worker in [
            "SUB_BACKEND",
            "SUB_FRONTEND",
            "SUB_DATOS",
            "SUB_INTEGRACIONES",
            "SUB_DEVOPS",
            "SUB_SEGURIDAD",
        ]:
            assert worker in p, f"Planificador must mention {worker}"

    def test_json_structure_mentions_componentes(self):
        assert "componentes" in agentes.SUB_PLANIFICADOR_SYSTEM

    def test_json_structure_mentions_objetivos(self):
        assert "objetivos" in agentes.SUB_PLANIFICADOR_SYSTEM

    def test_json_structure_mentions_total_hus_estimadas(self):
        assert "total_hus_estimadas" in agentes.SUB_PLANIFICADOR_SYSTEM

    def test_mentions_max_six_components(self):
        assert "6" in agentes.SUB_PLANIFICADOR_SYSTEM

    def test_mentions_justificacion(self):
        assert "justificacion" in agentes.SUB_PLANIFICADOR_SYSTEM

    def test_no_markdown_instruction(self):
        assert "sin markdown" in agentes.SUB_PLANIFICADOR_SYSTEM


# ---------------------------------------------------------------------------
# 4. Worker-specific specialization text
# ---------------------------------------------------------------------------

class TestWorkerSpecializations:
    def test_backend_mentions_rest(self):
        assert "REST" in agentes.SUB_BACKEND_SYSTEM

    def test_backend_has_placeholder_componente_nombre(self):
        assert "{componente_nombre}" in agentes.SUB_BACKEND_SYSTEM

    def test_backend_has_placeholder_componente_descripcion(self):
        assert "{componente_descripcion}" in agentes.SUB_BACKEND_SYSTEM

    def test_frontend_mentions_ui(self):
        assert "UI" in agentes.SUB_FRONTEND_SYSTEM or "interfaz" in agentes.SUB_FRONTEND_SYSTEM.lower()

    def test_frontend_has_placeholder_componente_nombre(self):
        assert "{componente_nombre}" in agentes.SUB_FRONTEND_SYSTEM

    def test_datos_mentions_migracion(self):
        assert "migra" in agentes.SUB_DATOS_SYSTEM.lower()

    def test_datos_has_placeholder_componente_nombre(self):
        assert "{componente_nombre}" in agentes.SUB_DATOS_SYSTEM

    def test_integraciones_mentions_external(self):
        p = agentes.SUB_INTEGRACIONES_SYSTEM.lower()
        assert "externo" in p or "externa" in p

    def test_integraciones_has_placeholder_componente_nombre(self):
        assert "{componente_nombre}" in agentes.SUB_INTEGRACIONES_SYSTEM

    def test_devops_mentions_cicd(self):
        p = agentes.SUB_DEVOPS_SYSTEM.lower()
        assert "ci/cd" in p or "pipeline" in p

    def test_devops_has_placeholder_componente_nombre(self):
        assert "{componente_nombre}" in agentes.SUB_DEVOPS_SYSTEM

    def test_seguridad_mentions_auth(self):
        p = agentes.SUB_SEGURIDAD_SYSTEM.lower()
        assert "autenticación" in p or "auth" in p

    def test_seguridad_has_placeholder_componente_nombre(self):
        assert "{componente_nombre}" in agentes.SUB_SEGURIDAD_SYSTEM


# ---------------------------------------------------------------------------
# 5. SUB_CRITICO_SYSTEM specifics
# ---------------------------------------------------------------------------

class TestSubCriticoSystem:
    def test_mentions_completitud_total(self):
        assert "completitudTotal" in agentes.SUB_CRITICO_SYSTEM

    def test_mentions_items_abiertos(self):
        assert "itemsAbiertos" in agentes.SUB_CRITICO_SYSTEM

    def test_mentions_items_cerrados(self):
        assert "itemsCerrados" in agentes.SUB_CRITICO_SYSTEM

    def test_mentions_hus_sin_cobertura(self):
        assert "husSinCoberturaSuficiente" in agentes.SUB_CRITICO_SYSTEM

    def test_mentions_workers_con_items_abiertos(self):
        assert "workersConItemsAbiertos" in agentes.SUB_CRITICO_SYSTEM

    def test_mentions_all_three_mandatory_criteria(self):
        p = agentes.SUB_CRITICO_SYSTEM
        assert "EXITOSO" in p
        assert "ERROR" in p
        assert "REGLA_NEGOCIO" in p

    def test_mentions_analisis(self):
        assert '"analisis"' in agentes.SUB_CRITICO_SYSTEM

    def test_no_markdown_instruction(self):
        assert "sin markdown" in agentes.SUB_CRITICO_SYSTEM


# ---------------------------------------------------------------------------
# 6. Shared schema rules (_WORKER_JSON_SCHEMA content tests via workers)
# ---------------------------------------------------------------------------

class TestWorkerJsonSchemaRules:
    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_pasos_flujo(self, prompt):
        assert "pasos_flujo" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_notas_tecnicas(self, prompt):
        assert "notas_tecnicas" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_modulos_impactados(self, prompt):
        assert "modulos_impactados" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_dependencias(self, prompt):
        assert "dependencias" in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_orden_field(self, prompt):
        assert '"orden"' in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_titulo_field(self, prompt):
        assert '"titulo"' in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_descripcion_field(self, prompt):
        assert '"descripcion"' in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_contains_analisis_field(self, prompt):
        assert '"analisis"' in prompt

    @pytest.mark.parametrize("prompt", ALL_WORKER_SYSTEMS)
    def test_no_repeat_hus_rule(self, prompt):
        """Each worker prompt must explicitly tell the LLM not to repeat HUs."""
        assert "No repitas HUs" in prompt


# ---------------------------------------------------------------------------
# 7. String immutability — constants are not accidentally mutated
# ---------------------------------------------------------------------------

class TestConstantsAreImmutable:
    def test_planificador_not_same_object_as_critico(self):
        assert agentes.SUB_PLANIFICADOR_SYSTEM is not agentes.SUB_CRITICO_SYSTEM

    def test_all_workers_distinct(self):
        ids = [id(p) for p in ALL_WORKER_SYSTEMS]
        # All six workers must be distinct objects
        assert len(set(ids)) == len(ALL_WORKER_SYSTEMS)
