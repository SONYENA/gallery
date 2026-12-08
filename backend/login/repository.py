from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from login.models import RefreshToken


def get_by_hash_for_update(db: Session, token_hash: str) -> RefreshToken | None:
    # 같은 토큰으로 동시에 요청이 와도 한 번만 교체되도록 행을 잠근다.
    return db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    )


def add(db: Session, token: RefreshToken) -> None:
    db.add(token)


def remove(db: Session, token: RefreshToken) -> None:
    db.delete(token)


def revoke_all_for_user(db: Session, user_id: int, now: datetime) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def delete_expired_for_user(db: Session, user_id: int, now: datetime) -> None:
    db.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id, RefreshToken.expires_at < now
        )
    )
