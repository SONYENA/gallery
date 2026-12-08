from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from notifications.models import Notification


def find_unread(db: Session, recipient_id: int, type: str, **target) -> Notification | None:
    query = select(Notification).where(
        Notification.recipient_id == recipient_id,
        Notification.type == type,
        Notification.is_read.is_(False),
    )
    for column, value in target.items():
        query = query.where(getattr(Notification, column) == value)
    return db.scalar(query.order_by(Notification.id.desc()).limit(1))


def list_for(
    db: Session, recipient_id: int, types: list[str] | None, limit: int, offset: int
) -> tuple[int, list[Notification]]:
    query = select(Notification).where(Notification.recipient_id == recipient_id)
    if types is not None:
        query = query.where(Notification.type.in_(types))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit).offset(offset)
    )
    return total, list(items)


def count_unread(db: Session, recipient_id: int) -> int:
    return db.scalar(
        select(func.count()).where(Notification.recipient_id == recipient_id, Notification.is_read.is_(False))
    )


def mark_read(db: Session, recipient_id: int, types: list[str] | None = None, notification_id: int | None = None) -> int:
    stmt = (
        update(Notification)
        .where(Notification.recipient_id == recipient_id, Notification.is_read.is_(False))
        .values(is_read=True)
        .execution_options(synchronize_session=False)
    )
    if types is not None:
        stmt = stmt.where(Notification.type.in_(types))
    if notification_id is not None:
        stmt = stmt.where(Notification.id == notification_id)
    return db.execute(stmt).rowcount


def bump(notification: Notification, actor_id: int, now: datetime) -> None:
    """같은 대상에 대한 읽지 않은 알림에 사람을 하나 더한다 ("soo님 외 3명")."""
    if notification.actor_id != actor_id:
        notification.actor_id = actor_id
        notification.actor_count += 1
    notification.created_at = now
