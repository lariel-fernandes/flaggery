"""initial revision

Revision ID: 4e6f9a060b83
Revises: 
Create Date: 2023-03-06 14:27:36.114560

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4e6f9a060b83'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'buckets',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('weight', sa.Integer, nullable=False),
    )


def downgrade() -> None:
    op.drop_table('buckets')
