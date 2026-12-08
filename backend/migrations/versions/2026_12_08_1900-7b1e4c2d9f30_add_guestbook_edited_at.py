"""add guestbook edited_at

Revision ID: 7b1e4c2d9f30
Revises: 5426c7ef9d4f
Create Date: 2026-12-08 19:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '7b1e4c2d9f30'
down_revision: Union[str, Sequence[str], None] = '5426c7ef9d4f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'guestbook_entries',
        sa.Column('edited_at', sa.DateTime().with_variant(mysql.DATETIME(fsp=6), 'mysql'), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('guestbook_entries', 'edited_at')
