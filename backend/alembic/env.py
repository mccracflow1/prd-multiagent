"""
Alembic env.py — SYNC SQLAlchemy engine (psycopg2).

Alembic CLI requires a synchronous driver. This file:
  - Reads DATABASE_URL from the environment (set by Docker Compose / .env).
  - Strips async driver prefixes so psycopg2 is used for migrations.
  - Does NOT import backend.config / pydantic-settings to avoid import-chain
    failures in minimal migration containers.
"""
import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

# ---------------------------------------------------------------------------
# Path bootstrap — allow "from backend.*" imports
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# ---------------------------------------------------------------------------
# Build a sync DATABASE_URL
# Default falls back to the compose network address (host = "postgres").
# ---------------------------------------------------------------------------
_raw_url = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@postgres:5432/botsquad_studio",
)

# Strip async driver prefixes → force psycopg2 (sync)
_sync_url = _raw_url.replace("postgresql+asyncpg://", "postgresql://")
_sync_url = _sync_url.replace("postgresql+psycopg://", "postgresql+psycopg2://")

# ---------------------------------------------------------------------------
# Alembic config object
# ---------------------------------------------------------------------------
config = context.config

# Inject the sync URL so engine_from_config picks it up
config.set_main_option("sqlalchemy.url", _sync_url)

# Set up logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ---------------------------------------------------------------------------
# Import models so Alembic can detect table metadata for autogenerate
# ---------------------------------------------------------------------------
from backend.database import Base  # noqa: F401, E402
import backend.models.domain  # noqa: F401, E402  — registers all tables in Base.metadata

target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Migration runners
# ---------------------------------------------------------------------------

_version_table = config.get_main_option("version_table", "alembic_version")


def run_migrations_offline() -> None:
    """Generate SQL without a live DB connection (--sql mode)."""
    context.configure(
        url=_sync_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        version_table=_version_table,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations with a live sync connection."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            version_table=_version_table,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
