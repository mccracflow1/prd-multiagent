"""add_repo_url_to_features

Revision ID: a1b2c3d4e5f6
Revises: d93fc0a2b5e8
Create Date: 2026-05-04

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'a1b2c3d4e5f6'
down_revision = 'd93fc0a2b5e8'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    exists = conn.execute(sa.text(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_name = 'features' AND column_name = 'repo_url'"
    )).fetchone()
    if not exists:
        op.add_column('features', sa.Column('repo_url', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('features', 'repo_url')
