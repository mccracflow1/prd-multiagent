"""merge heads: 51fd369d54ff and h3c4d5e6f7a8

Revision ID: z0000000000
Revises: 51fd369d54ff, h3c4d5e6f7a8
Create Date: 2026-06-02

"""
from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = 'z0000000000'
down_revision: Union[str, Sequence[str], None] = ('51fd369d54ff', 'h3c4d5e6f7a8')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
