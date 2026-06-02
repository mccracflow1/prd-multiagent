"""enriquecer_historias_usuario

Agrega campos enriquecidos a historias_usuario:
  - pasos_flujo        JSONB  list[str]  flujo paso a paso
  - notas_tecnicas     JSONB  list[str]  hints de implementación
  - story_points       INT    Fibonacci  esfuerzo estimado
  - dependencias       JSONB  list[str]  prereqs en texto libre
  - modulos_impactados JSONB  list[str]  servicios/módulos afectados
  - orden              INT               orden lógico dentro del componente

Extiende el enum escenario_gherkin con:
  - PERFORMANCE
  - SEGURIDAD
  - CONCURRENCIA

Revision ID: f1a2b3c4d5e6
Revises: d93fc0a2b5e8
Create Date: 2026-05-06
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = ("d93fc0a2b5e8", "a1b2c3d4e5f6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _col_exists(conn, table: str, column: str) -> bool:
    r = conn.execute(sa.text(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_name=:t AND column_name=:c"
    ), {"t": table, "c": column})
    return r.fetchone() is not None


def upgrade() -> None:
    conn = op.get_bind()
    # ── 1. Columnas nuevas en historias_usuario (todas nullable) ──────────────
    new_cols = [
        ("pasos_flujo",        JSONB),
        ("notas_tecnicas",     JSONB),
        ("story_points",       sa.Integer()),
        ("dependencias",       JSONB),
        ("modulos_impactados", JSONB),
        ("orden",              sa.Integer()),
    ]
    for col_name, col_type in new_cols:
        if not _col_exists(conn, "historias_usuario", col_name):
            op.add_column("historias_usuario", sa.Column(col_name, col_type, nullable=True))

    # ── 2. Extender enum escenario_gherkin ────────────────────────────────────
    op.execute("ALTER TYPE escenario_gherkin ADD VALUE IF NOT EXISTS 'PERFORMANCE'")
    op.execute("ALTER TYPE escenario_gherkin ADD VALUE IF NOT EXISTS 'SEGURIDAD'")
    op.execute("ALTER TYPE escenario_gherkin ADD VALUE IF NOT EXISTS 'CONCURRENCIA'")


def downgrade() -> None:
    # Eliminar columnas
    op.drop_column("historias_usuario", "orden")
    op.drop_column("historias_usuario", "modulos_impactados")
    op.drop_column("historias_usuario", "dependencias")
    op.drop_column("historias_usuario", "story_points")
    op.drop_column("historias_usuario", "notas_tecnicas")
    op.drop_column("historias_usuario", "pasos_flujo")
    # Nota: PostgreSQL no permite DROP VALUE en enums — los 3 valores quedan.
