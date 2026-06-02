"""Pytest configuration shared by all MCP tools tests."""
from __future__ import annotations

import uuid
import sys
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

# ─── Namespace isolation ────────────────────────────────────────────────────────
# backend/mcp shadows the top-level `mcp` package used by fastmcp.
# We must add the repo-root to sys.path so that `from mcp import McpError`
# resolves to the real mcp package *before* any backend.mcp import happens.
_repo_root = str(__file__).split('botsquad-studio')[0] + 'botsquad-studio'
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)


@pytest.fixture
def mock_db():
    """AsyncSession mock for use in tool tests."""
    db = MagicMock()
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    db.add = MagicMock()
    return db


@pytest.fixture
def mock_session(mock_db):
    """Yield the mock_db inside an async context manager matching get_session."""
    @asynccontextmanager
    async def _session():
        yield mock_db
    return _session


@pytest.fixture
def sample_feature_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_proyecto_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_sesion_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_plan_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_adr_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_prd_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_hu_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_tanda_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_nfr_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_componente_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_interrupt_id():
    return str(uuid.uuid4())


@pytest.fixture
def mock_feature_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.proyecto_id = uuid.uuid4()
    obj.titulo_idea = "Test Feature"
    obj.descripcion_idea = "Test description"
    obj.estado_flujo_feature = MagicMock(value="BORRADOR")
    obj.gi_artefacto_id = None
    obj.feature_padre_id = None
    obj.creado_en = MagicMock()
    obj.actualizado_en = MagicMock()
    return obj


@pytest.fixture
def mock_adr_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.proyecto_id = uuid.uuid4()
    obj.titulo = "ADR Test"
    obj.contexto = "Test context"
    obj.alternativas = None
    obj.decision_elegida = "Test decision"
    obj.consecuencias = "Test consequences"
    obj.tipo_adr = MagicMock(value="FORMAL")
    obj.alcance = MagicMock(value="PROYECTO")
    obj.capa = MagicMock(value="BACKEND")
    obj.grafo_origen = "GRAFO_2"
    obj.subagente = "test"
    obj.estado = MagicMock(value="BORRADOR")
    obj.creado_en = MagicMock()
    return obj


@pytest.fixture
def mock_artefacto_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.grafo_id = "GRAFO_0"
    obj.tipo_artefacto = MagicMock(value="SE_DIAG")
    obj.contenido = {"test": "content"}
    obj.version = 1
    obj.creado_en = MagicMock()
    return obj


@pytest.fixture
def mock_sesion_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.estado = MagicMock(value="ACTIVA")
    obj.numero_rondas = 0
    obj.iniciada_en = MagicMock()
    obj.cerrada_en = None
    obj.resumen_cierre = None
    return obj


@pytest.fixture
def mock_tanda_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.sesion_id = uuid.uuid4()
    obj.numero_ronda = 1
    obj.preguntas_por_worker = {}
    obj.aportes_workers = None
    obj.estado = MagicMock(value="PENDIENTE")
    obj.creada_en = MagicMock()
    return obj


@pytest.fixture
def mock_respuesta_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.tanda_id = uuid.uuid4()
    obj.actor_id = uuid.uuid4()
    obj.respuestas = {}
    obj.respondida_en = MagicMock()
    return obj


@pytest.fixture
def mock_prd_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.contenido_markdown = "# Test PRD"
    obj.conflictos_detectados = None
    obj.feedback_revision = None
    obj.estado = MagicMock(value="EN_CONSTRUCCION")
    obj.estado_feedback = None
    obj.version = 1
    obj.aprobado_por = None
    obj.aprobado_en = None
    obj.creado_en = MagicMock()
    return obj


@pytest.fixture
def mock_plan_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.componentes_desarrollo = {"objetivos": [], "componentes": []}
    obj.total_hus_estimadas = 5
    obj.estado = MagicMock(value="BORRADOR")
    obj.aprobado_por = None
    obj.aprobado_en = None
    obj.version = 1
    return obj


@pytest.fixture
def mock_hu_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.plan_desarrollo_id = uuid.uuid4()
    obj.titulo = "Test HU"
    obj.descripcion = "Test description"
    obj.worker_responsable = "worker1"
    obj.componente_desarrollo = "comp1"
    obj.estado = MagicMock(value="PENDIENTE_REVISION")
    obj.comentario_po = None
    obj.creada_en = MagicMock()
    obj.criterios = []
    return obj


@pytest.fixture
def mock_nfr_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.metrica = "p95_latency"
    obj.valor = 200.0
    obj.unidad = "ms"
    obj.tipo = MagicMock(value="LATENCIA")
    obj.estado = MagicMock(value="BORRADOR")
    obj.creado_en = MagicMock()
    return obj


@pytest.fixture
def mock_componente_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.nombre = "Test Component"
    obj.responsabilidad = "Test responsibility"
    obj.creado_en = MagicMock()
    return obj


@pytest.fixture
def mock_tecnologia_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.componente_tecnico_id = uuid.uuid4()
    obj.nombre = "Python"
    obj.version = "3.11"
    obj.justificacion = "Test justification"
    obj.creado_en = MagicMock()
    return obj


@pytest.fixture
def mock_interrupt_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.feature_id = uuid.uuid4()
    obj.grafo_id = "GRAFO_0"
    obj.thread_id = str(uuid.uuid4())
    obj.tipo = MagicMock(value="DIAGNOSTICO_REVISION")
    obj.estado = MagicMock(value="ESPERANDO_RESPUESTA")
    obj.payload = {}
    obj.respuesta = None
    obj.creado_en = MagicMock()
    obj.respondido_en = None
    return obj