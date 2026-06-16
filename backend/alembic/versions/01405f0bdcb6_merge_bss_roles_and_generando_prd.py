"""merge_bss_roles_and_generando_prd

Revision ID: 01405f0bdcb6
Revises: b2c3d4e5f6a7, g2b3c4d5e6f7
Create Date: 2026-05-13 13:57:37.787835

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '01405f0bdcb6'
down_revision: Union[str, Sequence[str], None] = ('b2c3d4e5f6a7', 'g2b3c4d5e6f7')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
