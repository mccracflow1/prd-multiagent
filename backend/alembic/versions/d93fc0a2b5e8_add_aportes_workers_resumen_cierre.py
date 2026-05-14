"""add_aportes_workers_resumen_cierre

Revision ID: d93fc0a2b5e8
Revises: eb80a0f04634
Create Date: 2026-05-04 15:51:33.326108

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd93fc0a2b5e8'
down_revision: Union[str, Sequence[str], None] = 'eb80a0f04634'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    from alembic import op as _op
    conn = _op.get_bind()
    result = conn.execute(sa.text(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_name = :t AND column_name = :c"
    ), {"t": table, "c": column})
    return result.fetchone() is not None


def upgrade() -> None:
    """Upgrade schema — idempotent."""
    if not _column_exists('sesiones_elicitacion', 'resumen_cierre'):
        op.add_column('sesiones_elicitacion', sa.Column('resumen_cierre', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    if not _column_exists('tandas_preguntas', 'aportes_workers'):
        op.add_column('tandas_preguntas', sa.Column('aportes_workers', postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('tandas_preguntas', 'aportes_workers')
    op.drop_column('sesiones_elicitacion', 'resumen_cierre')
