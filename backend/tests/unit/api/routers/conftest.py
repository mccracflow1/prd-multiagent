"""Conftest for unit tests of API routers.

Installs sys.modules stubs BEFORE any router module is imported, so that
the service/DB/model layers are replaced with lightweight mocks.

DESIGN NOTES
------------
Only ``backend.services`` (the package) and ``backend.api.dependencies``
are stubbed here.  All other modules (``backend.database``,
``backend.models.domain``, ``backend.schemas.*``) are left as real imports
so that non-router test directories (services/, models/, mcp_server/, …)
can import the genuine classes without contamination.

The ``backend.services`` stub is a *proper package* (has ``__path__``) so
that ``from backend.services.adr import ADRService`` transparently falls
through to the real service files when needed by service-unit tests.
"""
from __future__ import annotations

import sys
import types
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

# ── Common test constants ─────────────────────────────────────────────────────

NOW         = datetime(2024, 1, 1, 12, 0, tzinfo=timezone.utc)
FEATURE_ID  = uuid.UUID("11111111-1111-1111-1111-111111111111")
PROYECTO_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
OWNER_ID    = uuid.UUID("33333333-3333-3333-3333-333333333333")
ITEM_ID     = uuid.UUID("44444444-4444-4444-4444-444444444444")
OTHER_ID    = uuid.UUID("55555555-5555-5555-5555-555555555555")


# ── Stub builders ─────────────────────────────────────────────────────────────

def _mod(name: str, **attrs) -> types.ModuleType:
    """Create a simple stub module with given attributes."""
    m = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(m, k, v)
    return m


def _install_stubs() -> None:
    """Install *minimal* stubs into sys.modules (idempotent).

    Only stubs that are strictly necessary for router tests are installed:
    - ``backend.services``  – package with mock service instances
    - ``backend.services.graph_launcher`` – needed by features.py router
    - ``backend.api.dependencies`` – provides stub get_db / verify_service_token
    - ``backend.api.routers`` – package stub so sub-module imports work
    - ``backend.api`` / ``backend`` – parent packages

    Real modules (database, models, schemas, config, individual service
    sub-modules) are intentionally NOT stubbed so that non-router tests
    import the genuine implementations.
    """
    if "backend.services" in sys.modules and getattr(
        sys.modules["backend.services"], "__router_test_stub__", False
    ):
        return  # already installed by a previous collection pass

    # ── services (mock instances only; sub-modules stay real) ───────────────
    def _svc_mock() -> MagicMock:
        svc = MagicMock()
        for method in (
            "create", "get", "list", "update", "delete",
            "listar_por_feature", "listar_por_proyecto", "listar_por_hu",
            "listar_por_plan", "listar_por_sesion", "listar_por_componente",
            "consulta_inicial_grafo", "consulta_por_capa",
            "get_ultimo_por_tipo", "listar_versiones",
            "upsert", "transicionar", "cerrar_sesion_activa",
            "cerrar", "aprobar", "asociar_historias",
            "get_por_feature", "marcar_respondida",
            "marcar_con_prd", "registrar_feedback",
            "get_activo", "responder", "marcar_procesado",
        ):
            setattr(svc, method, AsyncMock())
        return svc

    _svc_names = [
        "adr_service", "artefacto_service", "componente_service",
        "criterio_service", "feature_service", "historia_service",
        "interrupt_service", "nfr_service", "plan_service",
        "prd_service", "proyecto_service", "respuesta_service",
        "sesion_service", "tanda_service", "tecnologia_service",
        "usuario_service",
    ]
    _class_names = [
        "ADRService", "ArtefactoMemoriaService", "ComponenteTecnicoService",
        "CriterioGherkinService", "FeatureService", "HistoriaUsuarioService",
        "InterruptHITLService", "NFRService", "PlanDesarrolloService",
        "PRDService", "ProyectoService", "RespuestaHumanoService",
        "SesionElicitacionService", "TandaPreguntasService",
        "TecnologiaService", "UsuarioService",
    ]

    # graph_launcher stub — GraphLauncherService must be a real class so
    # FastAPI can resolve `launcher: GraphLauncher` (Annotated) as a valid
    # dependency.
    from fastapi import Depends
    from typing import Annotated

    # Import the real EstadoFlujoFeature so the set values are genuine enums.
    # backend.models.domain is NOT stubbed so this resolves to the real class.
    try:
        from backend.models.domain import EstadoFlujoFeature as _EstadoFlujoFeature
    except Exception:
        # Fallback: create a minimal stub just for ESTADOS_INTERNOS_PERMITIDOS
        import enum
        _EstadoFlujoFeature = enum.Enum(  # type: ignore[assignment]
            "EstadoFlujoFeature",
            {v: v for v in ("ELICITANDO", "GI_FINAL_PENDIENTE")},
        )

    class GraphLauncherService:
        """Lightweight stub; individual test files set up real AsyncMock instances."""
        async def lanzar_grafo_0(self, *a, **kw): ...
        async def lanzar_grafo_1(self, *a, **kw): ...
        async def lanzar_grafo_2(self, *a, **kw): ...
        async def lanzar_grafo_3(self, *a, **kw): ...
        async def lanzar_grafo_4(self, *a, **kw): return ""

    def _get_graph_launcher():
        return GraphLauncherService()

    GraphLauncher = Annotated[GraphLauncherService, Depends(_get_graph_launcher)]

    launcher_mod = _mod(
        "backend.services.graph_launcher",
        GraphLauncherService=GraphLauncherService,
        GraphLauncher=GraphLauncher,
        _get_graph_launcher=_get_graph_launcher,
        ESTADOS_INTERNOS_PERMITIDOS={
            _EstadoFlujoFeature.ELICITANDO,
            _EstadoFlujoFeature.GI_FINAL_PENDIENTE,
        },
    )
    sys.modules["backend.services.graph_launcher"] = launcher_mod

    # Build services.__init__ stub — proper package so that sub-module imports
    # like ``from backend.services.adr import ADRService`` fall through to the
    # real files on disk.
    svc_init_attrs: dict = {}
    for svc_name in _svc_names:
        svc_init_attrs[svc_name] = _svc_mock()
    for cls_name in _class_names:
        svc_init_attrs[cls_name] = MagicMock()
    svc_init_attrs["CRUDBase"] = MagicMock()
    svc_init_attrs["GraphLauncherService"] = GraphLauncherService
    svc_init_attrs["GraphLauncher"] = GraphLauncher
    svc_init_attrs["ESTADOS_INTERNOS_PERMITIDOS"] = launcher_mod.ESTADOS_INTERNOS_PERMITIDOS

    from pathlib import Path as _SvcPath
    _svc_dir = str(_SvcPath(__file__).parent.parent.parent.parent.parent / "services")

    svc_init_mod = _mod("backend.services", **svc_init_attrs)
    svc_init_mod.__path__ = [_svc_dir]   # make it a proper package
    svc_init_mod.__package__ = "backend.services"
    svc_init_mod.__router_test_stub__ = True  # sentinel for idempotency check
    sys.modules["backend.services"] = svc_init_mod

    # ── backend.database ─────────────────────────────────────────────────────
    # Load the real backend.database with create_async_engine mocked so the
    # module-level engine/AsyncSessionLocal singletons are fakes (no real DB
    # connection required).  get_db stays the real function so test_database.py
    # tests pass; the real AsyncSession type annotation on get_db's signature
    # will NOT trip FastAPI because backend.api.dependencies.DbSession is
    # rebuilt below using our stub get_db as Depends target.
    if "backend.database" not in sys.modules:
        import importlib.util as _ilu
        from pathlib import Path as _Path
        from unittest.mock import MagicMock as _MM2, AsyncMock as _AM2, patch as _patch
        _backend_dir = _Path(__file__).parent.parent.parent.parent.parent
        _db_spec = _ilu.spec_from_file_location(
            "backend.database", _backend_dir / "database.py"
        )
        _db_mod = _ilu.module_from_spec(_db_spec)
        sys.modules["backend.database"] = _db_mod
        _mock_engine = _MM2()
        _mock_session = _MM2()
        with _patch("sqlalchemy.ext.asyncio.create_async_engine", return_value=_mock_engine), \
             _patch("sqlalchemy.ext.asyncio.async_sessionmaker", return_value=_mock_session):
            try:
                _db_spec.loader.exec_module(_db_mod)
            except Exception:
                # If loading still fails, add the minimum needed attrs
                _db_mod.get_db = None
                _db_mod.get_session = None
                _db_mod.Base = None

    # Ensure get_db is a simple async generator FastAPI can accept as Depends.
    # The real get_db has ``session_factory: async_sessionmaker[AsyncSession]``
    # as a default parameter which FastAPI tries to parse as a query parameter;
    # our stub avoids that.  test_database.py::TestGetDb tests are tested via
    # the real function loaded with a patched session factory.
    async def _stub_get_db():  # type: ignore[misc]
        yield object()

    # Keep the real get_db on the database module (for test_database.py) but
    # expose our stub as a separate attribute that backend.api.dependencies
    # will import when we load it below.
    _real_get_db = getattr(sys.modules["backend.database"], "get_db", None)
    sys.modules["backend.database"].get_db = _stub_get_db
    # Restore after backend.api.dependencies is loaded (see below).

    # ── api.dependencies ─────────────────────────────────────────────────────
    # Load the REAL backend.api.dependencies so that test_dependencies.py
    # can import genuine functions and patch settings/jwt into the module.
    if "backend.api.dependencies" not in sys.modules:
        import importlib.util as _ilu2
        from pathlib import Path as _Path2
        _backend_dir2 = _Path2(__file__).parent.parent.parent.parent.parent
        _deps_spec = _ilu2.spec_from_file_location(
            "backend.api.dependencies",
            _backend_dir2 / "api" / "dependencies.py",
        )
        _deps_real = _ilu2.module_from_spec(_deps_spec)
        sys.modules["backend.api.dependencies"] = _deps_real
        _deps_spec.loader.exec_module(_deps_real)

    # Restore the real get_db on backend.database so test_database.py tests
    # the actual implementation (now that api.dependencies has captured the
    # stub get_db reference for its own Depends).
    if _real_get_db is not None:
        sys.modules["backend.database"].get_db = _real_get_db

    # Patch settings on the real backend.api.dependencies module so that
    # verify_service_token accepts "test-token" in router integration tests.
    # test_dependencies.py uses per-test patch() calls that override this.
    from unittest.mock import MagicMock as _MM
    _fake_settings = _MM()
    _fake_settings.SERVICE_TOKEN = "test-token"
    _fake_settings.SECRET_KEY = "test-secret"
    _fake_settings.ALGORITHM = "HS256"
    sys.modules["backend.api.dependencies"].settings = _fake_settings

    # ── api.routers.__init__ ─────────────────────────────────────────────────
    # Must be a real package (has __path__) so sub-module imports work.
    routers_pkg = types.ModuleType("backend.api.routers")
    routers_pkg.__path__ = []  # marks it as a package
    routers_pkg.__package__ = "backend.api.routers"
    sys.modules["backend.api.routers"] = routers_pkg

    # ── api (parent package) ─────────────────────────────────────────────────
    if "backend.api" not in sys.modules:
        import importlib.util as _ilu
        from pathlib import Path as _Path
        _backend_dir = _Path(__file__).parent.parent.parent.parent.parent
        _api_init = _backend_dir / "api" / "__init__.py"
        if _api_init.exists():
            _api_spec = _ilu.spec_from_file_location("backend.api", _api_init)
            api_pkg = _ilu.module_from_spec(_api_spec)
            api_pkg.__path__ = [str(_backend_dir / "api")]
            api_pkg.__package__ = "backend.api"
            sys.modules["backend.api"] = api_pkg
        else:
            api_pkg = types.ModuleType("backend.api")
            api_pkg.__path__ = [str(_backend_dir / "api")]
            api_pkg.__package__ = "backend.api"
            sys.modules["backend.api"] = api_pkg

    if "backend" not in sys.modules:
        from pathlib import Path as _Path2
        _backend_dir2 = _Path2(__file__).parent.parent.parent.parent.parent
        backend_pkg = types.ModuleType("backend")
        backend_pkg.__path__ = [str(_backend_dir2)]
        backend_pkg.__package__ = "backend"
        sys.modules["backend"] = backend_pkg


_install_stubs()
