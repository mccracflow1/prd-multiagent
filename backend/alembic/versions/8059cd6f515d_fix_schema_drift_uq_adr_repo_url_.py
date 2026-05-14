"""fix_schema_drift_uq_adr_repo_url_resumen_cierre

Revision ID: 8059cd6f515d
Revises: g2b3c4d5e6f7
Create Date: 2026-05-13 21:22:35.370800+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '8059cd6f515d'
down_revision: Union[str, Sequence[str], None] = 'g2b3c4d5e6f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema — idempotent."""
    conn = op.get_bind()

    # 1. uq_adr_feature_titulo — already created by eb80a0f04634, guard anyway.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM pg_class WHERE relname = 'adrs' AND relkind = 'r'
            ) AND NOT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = 'uq_adr_feature_titulo'
                  AND conrelid = (SELECT oid FROM pg_class WHERE relname = 'adrs' AND relkind = 'r')
            ) THEN
                ALTER TABLE adrs ADD CONSTRAINT uq_adr_feature_titulo UNIQUE (feature_id, titulo);
            END IF;
        END
        $$;
    """)

    # 2. features.repo_url: only alter if current type is not already 'text'.
    row = conn.execute(sa.text(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name='features' AND column_name='repo_url'"
    )).fetchone()
    if row and row[0].lower() != 'text':
        op.alter_column('features', 'repo_url',
               existing_type=sa.VARCHAR(),
               type_=sa.Text(),
               existing_nullable=True)

    # 3. sesiones_elicitacion.resumen_cierre: only alter if current type is not jsonb.
    row2 = conn.execute(sa.text(
        "SELECT udt_name FROM information_schema.columns "
        "WHERE table_name='sesiones_elicitacion' AND column_name='resumen_cierre'"
    )).fetchone()
    if row2 and row2[0].lower() != 'jsonb':
        op.alter_column('sesiones_elicitacion', 'resumen_cierre',
               existing_type=sa.TEXT(),
               type_=postgresql.JSONB(astext_type=sa.Text()),
               existing_nullable=True,
               postgresql_using='resumen_cierre::jsonb')


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('sesiones_elicitacion', 'resumen_cierre',
               existing_type=postgresql.JSONB(astext_type=sa.Text()),
               type_=sa.TEXT(),
               existing_nullable=True)
    op.alter_column('features', 'repo_url',
               existing_type=sa.Text(),
               type_=sa.VARCHAR(),
               existing_nullable=True)
    op.drop_constraint('uq_adr_feature_titulo', 'adrs', type_='unique')
