"""add_generando_prd_estado

Agrega el valor GENERANDO_PRD al enum estado_flujo_feature de PostgreSQL.
Este estado representa la fase en la que el Grafo 4 está construyendo el PRD
a partir de las HUs aprobadas.

Revision ID: g2b3c4d5e6f7
Revises: f1a2b3c4d5e6
Create Date: 2026-05-07
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "g2b3c4d5e6f7"
down_revision: Union[str, Sequence[str], None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # PostgreSQL permite añadir valores a enums existentes con IF NOT EXISTS (v9.6+).
    # La posición 'BEFORE LISTA_PARA_DESARROLLO' mantiene el orden lógico del flujo.
    op.execute(
        "ALTER TYPE estado_flujo_feature ADD VALUE IF NOT EXISTS "
        "'GENERANDO_PRD' BEFORE 'LISTA_PARA_DESARROLLO'"
    )


def downgrade() -> None:
    # PostgreSQL no soporta eliminar valores de un enum sin DROP + RECREATE.
    # Se deja vacío intencionalmente; revertir requiere intervención manual.
    pass
