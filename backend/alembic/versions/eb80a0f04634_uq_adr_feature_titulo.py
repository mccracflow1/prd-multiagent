"""uq_adr_feature_titulo

Revision ID: eb80a0f04634
Revises: 
Create Date: 2026-04-30 19:16:09.938241

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'eb80a0f04634'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Idempotent: skip if table or constraint does not exist.
    # Using pg_class instead of ::regclass cast to avoid swallowed exceptions
    # when the 'adrs' table does not exist yet (cast raises, caught by DO block).
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM pg_class
                WHERE relname = 'adrs' AND relkind = 'r'
            ) AND NOT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = 'uq_adr_feature_titulo'
                  AND conrelid = (SELECT oid FROM pg_class WHERE relname = 'adrs' AND relkind = 'r')
            ) THEN
                ALTER TABLE adrs
                    ADD CONSTRAINT uq_adr_feature_titulo UNIQUE (feature_id, titulo);
            END IF;
        END
        $$;
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM pg_class
                WHERE relname = 'adrs' AND relkind = 'r'
            ) AND EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = 'uq_adr_feature_titulo'
                  AND conrelid = (SELECT oid FROM pg_class WHERE relname = 'adrs' AND relkind = 'r')
            ) THEN
                ALTER TABLE adrs DROP CONSTRAINT uq_adr_feature_titulo;
            END IF;
        END
        $$;
    """)

