"""add nickname and bio to users

Revision ID: 9870afdd78e2
Revises: 15182e62be64
Create Date: 2026-12-02 16:47:19.956782

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9870afdd78e2'
down_revision: Union[str, Sequence[str], None] = '15182e62be64'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 이미 가입한 사용자가 있으므로 비워 둔 채 추가하고, 닉네임을 아이디로 채운 뒤 필수로 바꾼다.
    op.add_column('users', sa.Column('nickname', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column('bio', sa.String(length=50), nullable=True))
    op.execute("UPDATE users SET nickname = username")
    op.alter_column(
        'users', 'nickname', existing_type=sa.String(length=20), nullable=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'bio')
    op.drop_column('users', 'nickname')
