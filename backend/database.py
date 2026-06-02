"""Asynchronous database configuration using SQLAlchemy 2.0.

This module is the single source of truth for:
  - AsyncEngine construction and connection-pool tuning.
  - AsyncSession factory (async_sessionmaker).
  - ORM declarative base (Base).
  - Session lifecycle helpers consumed by FastAPI DI and MCP tools.

Typical usage (FastAPI)::

    from backend.database import get_db

    @router.get("/items")
    async def list_items(db: AsyncSession = Depends(get_db)):
        ...

Typical usage (outside DI)::

    from backend.database import get_session

    async with get_session() as session:
        result = await session.execute(...)
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from .config import settings

# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class DatabaseSessionError(RuntimeError):
    """Raised when an unrecoverable error occurs during a database session.

    Wraps the original SQLAlchemy / database exception so callers can catch
    a single, application-defined type instead of bare ``Exception``.

    Attributes:
        original: The underlying exception that triggered the rollback.
    """

    def __init__(self, message: str, original: BaseException) -> None:
        """Initialise with a human-readable message and the root cause.

        Args:
            message: Human-readable description of the failure.
            original: The underlying exception caught during the session.
        """
        super().__init__(message)
        self.original = original


# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------

# Whether SQLAlchemy should echo generated SQL to stdout/logs.
_ENGINE_ECHO: bool = False

# Number of persistent connections maintained in the pool.
_POOL_SIZE: int = 10

# Extra connections allowed above _POOL_SIZE under peak load.
_MAX_OVERFLOW: int = 20

# Run a lightweight "SELECT 1" before handing a pooled connection to the app.
_POOL_PRE_PING: bool = True


# ---------------------------------------------------------------------------
# Engine factory
# ---------------------------------------------------------------------------


def _build_engine(database_url: str) -> AsyncEngine:
    """Construct and configure the async SQLAlchemy engine.

    Args:
        database_url: A SQLAlchemy-compatible async database URL.

    Returns:
        A fully configured AsyncEngine instance.
    """
    return create_async_engine(
        database_url,
        echo=_ENGINE_ECHO,
        pool_pre_ping=_POOL_PRE_PING,
        pool_size=_POOL_SIZE,
        max_overflow=_MAX_OVERFLOW,
        connect_args={"ssl": False},
    )


# ---------------------------------------------------------------------------
# Module-level singletons
# ---------------------------------------------------------------------------

engine: AsyncEngine = _build_engine(settings.DATABASE_URL)

AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


# ---------------------------------------------------------------------------
# ORM declarative base
# ---------------------------------------------------------------------------


class Base(DeclarativeBase):
    """Project-wide SQLAlchemy declarative base.

    All ORM model classes must inherit from this base so that Alembic
    migrations and ``Base.metadata`` operations cover every table.
    """


# ---------------------------------------------------------------------------
# Session lifecycle helper
# ---------------------------------------------------------------------------


@asynccontextmanager
async def _session_scope(
    session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
) -> AsyncGenerator[AsyncSession, None]:
    """Provide a transactional AsyncSession.

    Args:
        session_factory: Session factory. Defaults to AsyncSessionLocal.

    Yields:
        An AsyncSession bound to an active transaction.

    Raises:
        DatabaseSessionError: If an exception occurs during the yield block,
            after a rollback has been performed.
    """
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception as exc:
            await session.rollback()
            # Re-raise HTTPException directly so FastAPI can return the correct
            # HTTP status code (e.g. 409, 404) instead of wrapping in a 500.
            from fastapi import HTTPException as _HTTPException  # noqa: PLC0415
            if isinstance(exc, _HTTPException):
                raise
            raise DatabaseSessionError(
                f"Session rolled back due to: {exc!r}", original=exc
            ) from exc


# ---------------------------------------------------------------------------
# Public API: FastAPI dependency
# ---------------------------------------------------------------------------


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a managed AsyncSession.

    Yields:
        An active AsyncSession.

    Raises:
        DatabaseSessionError: Propagated from _session_scope.
    """
    async with _session_scope(AsyncSessionLocal) as session:
        yield session


# ---------------------------------------------------------------------------
# Public API: context-manager for use outside FastAPI DI
# ---------------------------------------------------------------------------


@asynccontextmanager
async def get_session(
    session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
) -> AsyncGenerator[AsyncSession, None]:
    """Async context manager for database sessions outside of FastAPI DI.

    Args:
        session_factory: Session factory. Defaults to AsyncSessionLocal.

    Yields:
        An active AsyncSession.

    Raises:
        DatabaseSessionError: Propagated from _session_scope.
    """
    async with _session_scope(session_factory) as session:
        yield session
