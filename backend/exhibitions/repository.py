from datetime import date

from datetime import datetime

from sqlalchemy import Select, delete, false, func, or_, select, update
from sqlalchemy.orm import Session

from exhibitions.models import Exhibition, OpenAlert


def get(db: Session, exhibition_id: int) -> Exhibition | None:
    return db.get(Exhibition, exhibition_id)


def get_by_slug(db: Session, slug: str) -> Exhibition | None:
    return db.scalar(select(Exhibition).where(Exhibition.share_slug == slug))


def slug_exists(db: Session, slug: str) -> bool:
    return db.scalar(select(Exhibition.id).where(Exhibition.share_slug == slug)) is not None


def list_by_owner(db: Session, owner_id: int, status: str | None) -> list[Exhibition]:
    query = select(Exhibition).where(Exhibition.owner_id == owner_id)
    if status is not None:
        query = query.where(Exhibition.status == status)
    return list(db.scalars(query.order_by(Exhibition.updated_at.desc(), Exhibition.id.desc())))


def count_by_status(db: Session, owner_id: int) -> dict[str, int]:
    rows = db.execute(
        select(Exhibition.status, func.count())
        .where(Exhibition.owner_id == owner_id)
        .group_by(Exhibition.status)
    )
    return {status: count for status, count in rows}


def count_by_owner(db: Session, owner_id: int) -> int:
    return db.scalar(select(func.count()).where(Exhibition.owner_id == owner_id))


def _published_by_owner(
    owner_id: int, visibilities: list[str] | None, open_on: date | None, exclude_id: int | None
) -> Select:
    """작가의 발행한 전시.

    visibilities: 이 공개 범위만 (None이면 전부)
    open_on: 이 날짜에 자동 비공개되지 않은 전시만 (None이면 상관없음)
    """
    query = select(Exhibition).where(Exhibition.owner_id == owner_id, Exhibition.status == "published")
    if visibilities is not None:
        query = query.where(Exhibition.visibility.in_(visibilities) if visibilities else false())
    if open_on is not None:
        query = query.where(
            or_(
                Exhibition.auto_close_after_end.is_(False),
                Exhibition.end_date.is_(None),
                Exhibition.end_date >= open_on,
            )
        )
    if exclude_id is not None:
        query = query.where(Exhibition.id != exclude_id)
    return query


def list_published_by_owner(
    db: Session,
    owner_id: int,
    visibilities: list[str] | None,
    open_on: date | None,
    exclude_id: int | None,
    limit: int,
    offset: int,
) -> tuple[int, list[Exhibition]]:
    query = _published_by_owner(owner_id, visibilities, open_on, exclude_id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.order_by(Exhibition.published_at.desc(), Exhibition.id.desc()).limit(limit).offset(offset)
    )
    return total, list(items)


def count_published_by_owner(
    db: Session, owner_id: int, visibilities: list[str] | None, open_on: date | None
) -> int:
    query = _published_by_owner(owner_id, visibilities, open_on, None)
    return db.scalar(select(func.count()).select_from(query.subquery()))


# ---------- 오픈 예약 ----------


def due_reminders(db: Session, now: datetime, until: datetime) -> list[int]:
    return list(
        db.scalars(
            select(Exhibition.id).where(
                Exhibition.status == "scheduled",
                Exhibition.open_reminder_sent_at.is_(None),
                Exhibition.opens_at > now,
                Exhibition.opens_at <= until,
            )
        )
    )


def due_openings(db: Session, now: datetime) -> list[int]:
    return list(
        db.scalars(select(Exhibition.id).where(Exhibition.status == "scheduled", Exhibition.opens_at <= now))
    )


def claim_reminder(db: Session, exhibition_id: int, now: datetime) -> bool:
    """D-1 알림을 보낼 차례를 차지한다. 서버가 여러 개여도 한 번만 True."""
    result = db.execute(
        update(Exhibition)
        .where(
            Exhibition.id == exhibition_id,
            Exhibition.status == "scheduled",
            Exhibition.open_reminder_sent_at.is_(None),
        )
        .values(open_reminder_sent_at=now, updated_at=Exhibition.updated_at)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def claim_opening(db: Session, exhibition_id: int, now: datetime) -> bool:
    """예약 전시를 발행 상태로 바꾼다. 서버가 여러 개여도 한 번만 True."""
    result = db.execute(
        update(Exhibition)
        .where(Exhibition.id == exhibition_id, Exhibition.status == "scheduled")
        .values(status="published", published_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def alert_user_ids(db: Session, exhibition_id: int) -> set[int]:
    return set(db.scalars(select(OpenAlert.user_id).where(OpenAlert.exhibition_id == exhibition_id)))


def count_alerts(db: Session, exhibition_id: int) -> int:
    return db.scalar(select(func.count()).where(OpenAlert.exhibition_id == exhibition_id))


def has_alert(db: Session, user_id: int, exhibition_id: int) -> bool:
    return db.get(OpenAlert, (user_id, exhibition_id)) is not None


def add_alert(db: Session, user_id: int, exhibition_id: int) -> None:
    db.add(OpenAlert(user_id=user_id, exhibition_id=exhibition_id))


def remove_alert(db: Session, user_id: int, exhibition_id: int) -> None:
    db.execute(delete(OpenAlert).where(OpenAlert.user_id == user_id, OpenAlert.exhibition_id == exhibition_id))
