"""Unit tests for backend/api/app.py.

Isolation strategy
------------------
``backend.api.app`` imports 17 router modules transitively through
``backend.api.routers.__init__``, which loads each router module.  Each real
router module creates an ``APIRouter`` with FastAPI dependencies that pull in
DB types — causing ``FastAPIError`` at collection time if imported for real.

We therefore inject fully-synthetic stub modules directly into ``sys.modules``
*before* importing (or reloading) ``backend.api.app``.  The stubs replace:

  * ``backend.database``               – avoids real DB engine construction
  * ``backend.models`` / ``backend.models.domain``  – avoids real ORM Base
  * ``backend.api.logging_filters``    – avoids real filter installation
  * ``backend.config``                 – avoids pydantic-settings I/O
  * ``backend.api.routers``            – the package object
  * ``backend.api.routers.<name>``     – each of the 17 router sub-modules

``AppModuleContext`` is a context manager that installs the stubs, loads
(or reloads) the app module so it binds the stub names, runs the test body,
then restores ``sys.modules`` to its pre-test state.
"""
from __future__ import annotations

import importlib
import sys
import types
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from httpx import ASGITransport, AsyncClient

# ---------------------------------------------------------------------------
# Constants mirrored from app.py
# ---------------------------------------------------------------------------
_TITLE = "BotSquad Studio API"
_VERSION = "0.1.0"
_DESCRIPTION = "API REST para el portal BotSquad Studio (canal aplicación)."

_ROUTER_NAMES = [
    "proyectos", "features", "usuarios", "interrupts", "sesiones",
    "tandas", "respuestas", "componentes", "tecnologias", "adrs",
    "nfrs", "artefactos", "planes", "historias", "criterios", "prds",
    "internal",
]
_NUM_ROUTERS = len(_ROUTER_NAMES)  # 17

# All sys.modules keys that our stubs touch (plus the app module itself)
_STUB_KEYS = [
    "backend.database",
    "backend.models",
    "backend.models.domain",
    "backend.api.logging_filters",
    "backend.config",
    "backend.api.routers",
    "backend.api.app",
    *[f"backend.api.routers.{n}" for n in _ROUTER_NAMES],
]


# ---------------------------------------------------------------------------
# Mock factories
# ---------------------------------------------------------------------------

def _make_mock_engine() -> tuple[MagicMock, AsyncMock]:
    """Return (engine_mock, conn_mock) with async-compatible context manager."""
    conn = AsyncMock()
    conn.run_sync = AsyncMock()

    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=conn)
    ctx.__aexit__ = AsyncMock(return_value=False)

    engine = MagicMock()
    engine.begin.return_value = ctx
    engine.dispose = AsyncMock()
    return engine, conn


def _make_mock_settings(origins: list[str] | None = None) -> MagicMock:
    s = MagicMock()
    s.get_cors_origins.return_value = origins or ["http://localhost:4200"]
    return s


# ---------------------------------------------------------------------------
# AppModuleContext – installs stubs, loads app, tears down
# ---------------------------------------------------------------------------

class AppModuleContext:
    """Context manager: install stub modules → reload backend.api.app → yield.

    Attributes after ``__enter__``:
        app_module:     The reloaded ``backend.api.app`` module.
        engine_mock:    The mock passed to ``backend.database.engine``.
        conn_mock:      The mock connection returned by ``engine.begin()``.
        base_mock:      The mock bound to ``backend.models.domain.Base``.
        settings_mock:  The mock bound to ``backend.config.settings``.
        install_mock:   The mock bound to ``install_suppress_access_noise``.
        router_mods:    Dict ``{name: stub_module}`` for all 17 routers.
    """

    def __init__(
        self,
        *,
        origins: list[str] | None = None,
        engine_mock: MagicMock | None = None,
        conn_mock: AsyncMock | None = None,
        base_mock: MagicMock | None = None,
        settings_mock: MagicMock | None = None,
    ) -> None:
        if engine_mock is None:
            engine_mock, conn_mock = _make_mock_engine()
        self.engine_mock = engine_mock
        self.conn_mock = conn_mock
        self.base_mock = base_mock or MagicMock()
        self.settings_mock = settings_mock or _make_mock_settings(origins)
        self.install_mock = MagicMock()
        self.router_mods: dict[str, types.ModuleType] = {}
        self.app_module: types.ModuleType | None = None
        self._saved: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Internal stub construction
    # ------------------------------------------------------------------

    def _build_stubs(self) -> dict[str, types.ModuleType]:
        stubs: dict[str, Any] = {}

        # backend.database
        db = types.ModuleType("backend.database")
        db.engine = self.engine_mock
        stubs["backend.database"] = db

        # backend.config  — must expose .settings
        cfg = types.ModuleType("backend.config")
        cfg.settings = self.settings_mock
        stubs["backend.config"] = cfg

        # backend.models  +  backend.models.domain
        stubs["backend.models"] = types.ModuleType("backend.models")
        domain = types.ModuleType("backend.models.domain")
        domain.Base = self.base_mock
        stubs["backend.models.domain"] = domain

        # backend.api.logging_filters
        lf = types.ModuleType("backend.api.logging_filters")
        lf.install_suppress_access_noise = self.install_mock
        stubs["backend.api.logging_filters"] = lf

        # backend.api.routers (package) + 17 sub-modules
        routers_pkg = types.ModuleType("backend.api.routers")
        stubs["backend.api.routers"] = routers_pkg
        for name in _ROUTER_NAMES:
            rmod = types.ModuleType(f"backend.api.routers.{name}")
            rmod.router = MagicMock(name=f"{name}.router")
            stubs[f"backend.api.routers.{name}"] = rmod
            setattr(routers_pkg, name, rmod)
            self.router_mods[name] = rmod

        return stubs

    # ------------------------------------------------------------------
    # Context manager protocol
    # ------------------------------------------------------------------

    def __enter__(self) -> "AppModuleContext":
        # Snapshot current state for all keys we will touch
        for key in _STUB_KEYS:
            self._saved[key] = sys.modules.get(key)

        # Install stubs into sys.modules
        stubs = self._build_stubs()
        sys.modules.update(stubs)

        # Load / reload backend.api.app so it picks up the stubs.
        # We must evict the cached module first; otherwise reload() re-executes
        # the same module object in-place (no new attribute binding).
        sys.modules.pop("backend.api.app", None)
        self.app_module = importlib.import_module("backend.api.app")
        return self

    def __exit__(self, *_: object) -> None:
        # Restore sys.modules to its pre-test state
        for key, original in self._saved.items():
            if original is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = original


# ---------------------------------------------------------------------------
# Tests – create_app() metadata
# ---------------------------------------------------------------------------

class TestCreateAppMetadata:
    def test_returns_fastapi_instance(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        assert isinstance(app, FastAPI)

    def test_title(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        assert app.title == _TITLE

    def test_version(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        assert app.version == _VERSION

    def test_description(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        assert app.description == _DESCRIPTION

    def test_lifespan_context_is_set(self):
        """The FastAPI router must carry the lifespan context manager."""
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        assert app.router.lifespan_context is not None


# ---------------------------------------------------------------------------
# Tests – CORS middleware
# ---------------------------------------------------------------------------

class TestCorsMiddleware:
    def _get_cors(self, app: FastAPI) -> Any:
        return next(m for m in app.user_middleware if m.cls is CORSMiddleware)

    def test_cors_middleware_present(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        cors_entries = [m for m in app.user_middleware if m.cls is CORSMiddleware]
        assert len(cors_entries) == 1

    def test_cors_origins_from_settings(self):
        expected = ["http://example.com", "http://other.org"]
        with AppModuleContext(origins=expected) as ctx:
            app = ctx.app_module.create_app()
        cors = self._get_cors(app)
        assert cors.kwargs["allow_origins"] == expected

    def test_cors_allow_credentials_true(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        cors = self._get_cors(app)
        assert cors.kwargs["allow_credentials"] is True

    def test_cors_allow_methods_wildcard(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        cors = self._get_cors(app)
        assert cors.kwargs["allow_methods"] == ["*"]

    def test_cors_allow_headers_wildcard(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()
        cors = self._get_cors(app)
        assert cors.kwargs["allow_headers"] == ["*"]

    def test_settings_get_cors_origins_called_once(self):
        mock_settings = _make_mock_settings()
        with AppModuleContext(settings_mock=mock_settings) as ctx:
            ctx.app_module.create_app()
        mock_settings.get_cors_origins.assert_called_once()


# ---------------------------------------------------------------------------
# Tests – router registration
# ---------------------------------------------------------------------------

class TestRouterRegistration:
    def test_include_router_called_17_times(self):
        with AppModuleContext() as ctx:
            call_count = 0
            original = FastAPI.include_router

            def counting_ir(self_app, router, **kwargs):
                nonlocal call_count
                call_count += 1
                return original(self_app, router, **kwargs)

            with patch.object(FastAPI, "include_router", counting_ir):
                ctx.app_module.create_app()

        assert call_count == _NUM_ROUTERS

    def test_each_router_object_passed_in_order(self):
        """The .router attribute from each stub module is passed in the
        exact order declared in _ROUTER_NAMES."""
        with AppModuleContext() as ctx:
            passed: list[Any] = []
            original = FastAPI.include_router

            def capturing(self_app, router, **kwargs):
                passed.append(router)
                return original(self_app, router, **kwargs)

            with patch.object(FastAPI, "include_router", capturing):
                ctx.app_module.create_app()

            expected = [ctx.router_mods[n].router for n in _ROUTER_NAMES]

        assert passed == expected

    def test_register_routers_custom_prefix(self):
        """`_register_routers(app, prefix='/v2')` passes the prefix to every call."""
        with AppModuleContext() as ctx:
            app = FastAPI()
            with patch.object(app, "include_router") as mock_ir:
                ctx.app_module._register_routers(app, prefix="/v2")

        assert mock_ir.call_count == _NUM_ROUTERS
        for c in mock_ir.call_args_list:
            assert c.kwargs.get("prefix") == "/v2"

    def test_register_routers_default_empty_prefix(self):
        """`_register_routers(app)` defaults to an empty-string prefix."""
        with AppModuleContext() as ctx:
            app = FastAPI()
            with patch.object(app, "include_router") as mock_ir:
                ctx.app_module._register_routers(app)

        for c in mock_ir.call_args_list:
            assert c.kwargs.get("prefix", "") == ""


# ---------------------------------------------------------------------------
# Tests – /health endpoint
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_returns_200(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")

        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_health_response_body(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")

        assert resp.json() == {"status": "ok", "service": "botsquad-studio-api"}

    def test_health_route_has_health_tag(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()

        health_routes = [r for r in app.routes if getattr(r, "path", None) == "/health"]
        assert len(health_routes) == 1
        assert "health" in health_routes[0].tags

    def test_health_route_method_is_get(self):
        with AppModuleContext() as ctx:
            app = ctx.app_module.create_app()

        health_routes = [r for r in app.routes if getattr(r, "path", None) == "/health"]
        assert "GET" in health_routes[0].methods


# ---------------------------------------------------------------------------
# Tests – lifespan async context manager
# ---------------------------------------------------------------------------

class TestLifespan:
    @pytest.mark.asyncio
    async def test_lifespan_calls_engine_begin(self):
        engine_mock, conn_mock = _make_mock_engine()
        with AppModuleContext(engine_mock=engine_mock, conn_mock=conn_mock) as ctx:
            async with ctx.app_module.lifespan(MagicMock(spec=FastAPI)):
                pass
        engine_mock.begin.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifespan_calls_run_sync_with_create_all(self):
        engine_mock, conn_mock = _make_mock_engine()
        base_mock = MagicMock()
        with AppModuleContext(
            engine_mock=engine_mock, conn_mock=conn_mock, base_mock=base_mock
        ) as ctx:
            async with ctx.app_module.lifespan(MagicMock(spec=FastAPI)):
                pass

        conn_mock.run_sync.assert_called_once()
        # The argument must be Base.metadata.create_all from the loaded module
        called_with = conn_mock.run_sync.call_args[0][0]
        assert called_with is ctx.app_module.Base.metadata.create_all

    @pytest.mark.asyncio
    async def test_lifespan_enters_and_exits_engine_context(self):
        engine_mock, conn_mock = _make_mock_engine()
        with AppModuleContext(engine_mock=engine_mock, conn_mock=conn_mock) as ctx:
            async with ctx.app_module.lifespan(MagicMock(spec=FastAPI)):
                pass
        ctx_mgr = engine_mock.begin.return_value
        ctx_mgr.__aenter__.assert_called_once()
        ctx_mgr.__aexit__.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifespan_disposes_engine_after_yield(self):
        engine_mock, conn_mock = _make_mock_engine()
        with AppModuleContext(engine_mock=engine_mock, conn_mock=conn_mock) as ctx:
            async with ctx.app_module.lifespan(MagicMock(spec=FastAPI)):
                # dispose must NOT be called before the yield returns
                engine_mock.dispose.assert_not_called()
        engine_mock.dispose.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifespan_yields_control_to_caller(self):
        engine_mock, conn_mock = _make_mock_engine()
        with AppModuleContext(engine_mock=engine_mock, conn_mock=conn_mock) as ctx:
            reached = False
            async with ctx.app_module.lifespan(MagicMock(spec=FastAPI)):
                reached = True
        assert reached


# ---------------------------------------------------------------------------
# Tests – module-level side effects
# ---------------------------------------------------------------------------

class TestModuleLevelSideEffects:
    def test_install_suppress_called_on_module_load(self):
        """``install_suppress_access_noise()`` is called at module level."""
        with AppModuleContext() as ctx:
            # The call happens during import inside __enter__
            ctx.install_mock.assert_called_once()
