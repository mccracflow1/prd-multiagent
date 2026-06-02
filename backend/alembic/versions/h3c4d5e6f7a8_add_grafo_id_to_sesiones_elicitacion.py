"""add_grafo_id_to_sesiones_elicitacion

Revision ID: h3c4d5e6f7a8
Revises: 8059cd6f515d
Create Date: 2026-05-20 00:00:00.000000+00:00

Discriminador de grafo en sesiones_elicitacion.
Permite que Grafo 1 (elicitación) y Grafo 2 (definición técnica) coexistan
en la misma tabla sin colisión al leer la sesión activa por feature_id.

Valores posibles: 'GRAFO_1' | 'GRAFO_2'
Default 'GRAFO_1' para backfill automático de sesiones pre-existentes.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "h3c4d5e6f7a8"
down_revision: Union[str, Sequence[str], None] = "8059cd6f515d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Agrega columna grafo_id a sesiones_elicitacion — idempotente."""
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = 'sesiones_elicitacion'
                  AND column_name = 'grafo_id'
            ) THEN
                ALTER TABLE sesiones_elicitacion
                    ADD COLUMN grafo_id VARCHAR(50) NOT NULL DEFAULT 'GRAFO_1';
            END IF;
        END
        $$;
    """)


def downgrade() -> None:
    """Elimina columna grafo_id de sesiones_elicitacion."""
    op.drop_column("sesiones_elicitacion", "grafo_id")
