"""Unit tests for backend/database.py.

All external dependencies (SQLAlchemy engine, session factory, settings) are
mocked so that no real database connections are ever opened.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch, call

import pytest
from sqlalchemy.orm import DeclarativeBase


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_session_mock() -> AsyncMock:
    """Create a fully mocked AsyncSession."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    return session


def _make_session_factory(session: AsyncMock) -> MagicMock:
    """Create a mock async_sessionmaker that yields the given session."""
    def _side_effect(*args, **kwargs):
        @asynccontextmanager
        async def _inner():
            yield session
        return _inner()

    factory = MagicMock()
    factory.side_effect = _side_effect
    return factory


# ---------------------------------------------------------------------------
# TestDatabaseSessionError
# ---------------------------------------------------------------------------

class TestDatabaseSessionError:
    def test_inherits_runtime_error_happy_path(self):
        from backend.database import DatabaseSessionError
        assert issubclass(DatabaseSessionError, RuntimeError)

    def test_message_stored_happy_path(self):
        from backend.database import DatabaseSessionError
        original = ValueError("original")
        err = DatabaseSessionError("db failed", original)
        assert "db failed" in str(err)

    def test_original_attribute_happy_path(self):
        from backend.database import DatabaseSessionError
        original = ValueError("root cause")
        err = DatabaseSessionError("wrapped", original)
        assert err.original is original

    def test_raise_and_catch_as_runtime_error_happy_path(self):
        from backend.database import DatabaseSessionError
        with pytest.raises(RuntimeError):
            raise DatabaseSessionError("err", Exception("x"))

    def test_raise_and_catch_as_database_session_error_happy_path(self):
        from backend.database import DatabaseSessionError
        with pytest.raises(DatabaseSessionError):
            raise DatabaseSessionError("err", Exception("x"))

    def test_original_preserved_through_raise_edge_case(self):
        from backend.database import DatabaseSessionError
        inner = TypeError("inner")
        try:
            raise DatabaseSessionError("outer", inner)
        except DatabaseSessionError as e:
            assert e.original is inner


# ---------------------------------------------------------------------------
# TestBuildEngine
# ---------------------------------------------------------------------------

class TestBuildEngine:
    def test_calls_create_async_engine_with_correct_kwargs_happy_path(self):
        with patch("backend.database.create_async_engine") as mock_cae:
            mock_engine = MagicMock()
            mock_cae.return_value = mock_engine
            from backend.database import _build_engine, _ENGINE_ECHO, _POOL_PRE_PING, _POOL_SIZE, _MAX_OVERFLOW
            result = _build_engine("sqlite+aiosqlite:///:memory:")
            mock_cae.assert_called_once_with(
                "sqlite+aiosqlite:///:memory:",
                echo=_ENGINE_ECHO,
                pool_pre_ping=_POOL_PRE_PING,
                pool_size=_POOL_SIZE,
                max_overflow=_MAX_OVERFLOW,
                connect_args={"ssl": False},
            )
            assert result is mock_engine

    def test_constants_have_correct_values_happy_path(self):
        from backend.database import _ENGINE_ECHO, _POOL_PRE_PING, _POOL_SIZE, _MAX_OVERFLOW
        assert _ENGINE_ECHO is False
        assert _POOL_PRE_PING is True
        assert _POOL_SIZE == 10
        assert _MAX_OVERFLOW == 20

    def test_returns_engine_from_factory_happy_path(self):
        with patch("backend.database.create_async_engine") as mock_cae:
            sentinel = MagicMock()
            mock_cae.return_value = sentinel
            from backend.database import _build_engine
            result = _build_engine("postgresql+asyncpg://x:y@z/db")
            assert result is sentinel


# ---------------------------------------------------------------------------
# TestSessionScope
# ---------------------------------------------------------------------------

class TestSessionScope:
    @pytest.mark.asyncio
    async def test_yields_session_and_commits_happy_path(self):
        from backend.database import _session_scope
        session = _make_session_mock()
        factory = _make_session_factory(session)
        async with _session_scope(session_factory=factory) as s:
            assert s is session
        session.commit.assert_awaited_once()
        session.rollback.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_rollback_on_exception_and_raises_database_session_error(self):
        from backend.database import _session_scope, DatabaseSessionError
        session = _make_session_mock()
        factory = _make_session_factory(session)
        with pytest.raises(DatabaseSessionError) as exc_info:
            async with _session_scope(session_factory=factory) as s:
                raise ValueError("boom")
        session.rollback.assert_awaited_once()
        session.commit.assert_not_awaited()
        assert exc_info.value.original.__class__ is ValueError

    @pytest.mark.asyncio
    async def test_error_message_contains_repr_of_original(self):
        from backend.database import _session_scope, DatabaseSessionError
        session = _make_session_mock()
        factory = _make_session_factory(session)
        with pytest.raises(DatabaseSessionError) as exc_info:
            async with _session_scope(session_factory=factory) as s:
                raise RuntimeError("my error")
        assert "my error" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_exception_chained_via_cause(self):
        from backend.database import _session_scope, DatabaseSessionError
        session = _make_session_mock()
        factory = _make_session_factory(session)
        original = ValueError("chain test")
        with pytest.raises(DatabaseSessionError) as exc_info:
            async with _session_scope(session_factory=factory) as s:
                raise original
        assert exc_info.value.__cause__ is original


# ---------------------------------------------------------------------------
# TestGetDb
# ---------------------------------------------------------------------------

class TestGetDb:
    @pytest.mark.asyncio
    async def test_yields_session_happy_path(self):
        from backend.database import get_session
        session = _make_session_mock()
        factory = _make_session_factory(session)
        collected = []
        async with get_session(session_factory=factory) as s:
            collected.append(s)
        assert collected == [session]

    @pytest.mark.asyncio
    async def test_commits_on_success_happy_path(self):
        from backend.database import get_session
        session = _make_session_mock()
        factory = _make_session_factory(session)
        async with get_session(session_factory=factory) as _:
            pass
        session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_raises_database_session_error_on_commit_failure(self):
        from backend.database import get_session, DatabaseSessionError
        session = _make_session_mock()
        session.commit.side_effect = Exception("commit failed")
        factory = _make_session_factory(session)
        with pytest.raises(DatabaseSessionError):
            async with get_session(session_factory=factory) as _:
                pass

    @pytest.mark.asyncio
    async def test_triggers_rollback_when_commit_fails(self):
        from backend.database import get_session, DatabaseSessionError
        session = _make_session_mock()
        session.commit.side_effect = Exception("commit failed")
        factory = _make_session_factory(session)
        with pytest.raises(DatabaseSessionError):
            async with get_session(session_factory=factory) as _:
                pass
        session.rollback.assert_awaited_once()


# ---------------------------------------------------------------------------
# TestGetSession
# ---------------------------------------------------------------------------

class TestGetSession:
    @pytest.mark.asyncio
    async def test_yields_session_happy_path(self):
        from backend.database import get_session
        session = _make_session_mock()
        factory = _make_session_factory(session)
        async with get_session(session_factory=factory) as s:
            assert s is session

    @pytest.mark.asyncio
    async def test_commits_on_success_happy_path(self):
        from backend.database import get_session
        session = _make_session_mock()
        factory = _make_session_factory(session)
        async with get_session(session_factory=factory) as _:
            pass
        session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_raises_database_session_error_on_inner_exception(self):
        from backend.database import get_session, DatabaseSessionError
        session = _make_session_mock()
        factory = _make_session_factory(session)
        with pytest.raises(DatabaseSessionError):
            async with get_session(session_factory=factory) as _:
                raise RuntimeError("inner error")

    @pytest.mark.asyncio
    async def test_triggers_rollback_on_inner_exception(self):
        from backend.database import get_session, DatabaseSessionError
        session = _make_session_mock()
        factory = _make_session_factory(session)
        with pytest.raises(DatabaseSessionError):
            async with get_session(session_factory=factory) as _:
                raise RuntimeError("inner error")
        session.rollback.assert_awaited_once()


# ---------------------------------------------------------------------------
# TestBase
# ---------------------------------------------------------------------------

class TestBase:
    def test_is_declarative_base_subclass_happy_path(self):
        from backend.database import Base
        assert issubclass(Base, DeclarativeBase)

    def test_has_metadata_attribute_happy_path(self):
        from backend.database import Base
        assert hasattr(Base, "metadata")

    def test_has_registry_attribute_happy_path(self):
        from backend.database import Base
        assert hasattr(Base, "registry")


# ---------------------------------------------------------------------------
# TestModuleLevelSingletons
# ---------------------------------------------------------------------------

class TestModuleLevelSingletons:
    def test_engine_exists_happy_path(self):
        from backend.database import engine
        assert engine is not None

    def test_async_session_local_exists_happy_path(self):
        from backend.database import AsyncSessionLocal
        assert AsyncSessionLocal is not None
