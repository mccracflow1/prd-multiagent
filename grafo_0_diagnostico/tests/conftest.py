"""Fixtures compartidos para tests de grafo_0_diagnostico."""
from __future__ import annotations

from typing import Any

import pytest
from langgraph.checkpoint.memory import MemorySaver

from grafo_0.estado import Grafo0Estado, estado_inicial


@pytest.fixture
def feature_id() -> str:
    return "550e8400-e29b-41d4-a716-446655440000"


@pytest.fixture
def proyecto_id() -> str:
    return "660e8400-e29b-41d4-a716-446655440001"


@pytest.fixture
def estado_base(feature_id: str, proyecto_id: str) -> Grafo0Estado:
    """Estado inicial con datos básicos de una feature válida."""
    estado = estado_inicial(feature_id)
    estado["proyecto_id"] = proyecto_id
    estado["titulo_idea"] = "Portal de autogestión de facturas"
    estado["descripcion_idea"] = (
        "Permitir al cliente descargar, visualizar y disputar facturas "
        "desde la web sin necesidad de llamar al call center."
    )
    estado["lt_responsable_id"] = "lt-uuid-001"
    return estado


@pytest.fixture
def memory_saver() -> MemorySaver:
    """InMemorySaver para tests sin PostgreSQL."""
    return MemorySaver()


@pytest.fixture
def mock_mcp_contexto() -> dict[str, Any]:
    """Mock del payload retornado por Tool Contexto."""
    return {
        "titulo_idea": "Portal de autogestión de facturas",
        "descripcion_idea": (
            "Permitir al cliente descargar, visualizar y disputar facturas "
            "desde la web sin necesidad de llamar al call center."
        ),
        "proyecto_id": "660e8400-e29b-41d4-a716-446655440001",
        "lt_responsable_id": "lt-uuid-001",
    }


@pytest.fixture
def mock_se_diag(feature_id: str) -> dict[str, Any]:
    """Mock de un SE_DIAG válido."""
    return {
        "tipo_artefacto": "SE_DIAG",
        "feature_id": feature_id,
        "vaciosDetectados": [
            {
                "area": "Roles de usuario",
                "descripcion": "No se especifica qué roles tienen acceso a esta funcionalidad.",
            }
        ],
        "supuestosImplicitos": [
            {
                "supuesto": "El cliente tiene cuenta activa",
                "riesgo": "Si aplica a usuarios sin cuenta, incluye flujo de registro.",
            }
        ],
        "contradiccionesDetectadas": [],
        "evaluacionAlcance": {
            "tipo": "FEATURE",
            "justificacion": "Alcance acotado y valor de usuario directo identificable.",
            "recomendacion": None,
        },
        "conflictosADR": [],
        "correccionesPO": None,
        "version": 1,
    }


@pytest.fixture
def mock_se_comp(feature_id: str) -> dict[str, Any]:
    """Mock de un SE_COMP válido con las 5 dimensiones obligatorias."""
    return {
        "tipo_artefacto": "SE_COMP",
        "feature_id": feature_id,
        "queSeVaAConstruir": "Módulo de exportación de reportes de facturación en formato PDF y CSV",
        "objetivoNegocio": "Reducir llamadas al call center por consultas de factura en un 30%",
        "valorEntregado": "El cliente puede descargar su factura sin asistencia humana",
        "alcance": "Descarga PDF/CSV de facturas de los últimos 12 meses",
        "fueraDeAlcance": "Pago de facturas, disputa de cargos",
        "dependenciasConocidas": [
            {
                "nombre": "Billing Core API",
                "tipo": "SERVICIO",
                "descripcion": "Fuente de datos de facturación",
            }
        ],
        "correccionesPO": None,
        "version": 1,
    }


@pytest.fixture
def mock_interrupt(feature_id: str) -> dict[str, Any]:
    """Mock de un InterruptHITL en estado ESPERANDO_RESPUESTA."""
    return {
        "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
        "feature_id": feature_id,
        "grafo": "GRAFO_0",
        "tipo": "DIAGNOSTICO_REVISION",
        "estado": "ESPERANDO_RESPUESTA",
        "payload": {
            "se_diag": {},
            "es_actualizacion": False,
        },
        "respuesta": None,
        "tipo_respuesta": None,
    }
