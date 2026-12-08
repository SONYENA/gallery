from typing import Literal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from guestbook.models import GuestbookEntry, GuestbookLike


def get(db: Session, entry_id: int) -> GuestbookEntry | None:
    return db.get(GuestbookEntry, entry_id)


def count_by_exhibition(db: Session, exhibition_id: int) -> int:
    return db.scalar(select(func.count()).where(GuestbookEntry.exhibition_id == exhibition_id))


def list_by_exhibition(
    db: Session, exhibition_id: int, sort: Literal["latest", "likes"], limit: int, offset: int
) -> list[GuestbookEntry]:
    query = select(GuestbookEntry).where(GuestbookEntry.exhibition_id == exhibition_id)
    latest = (GuestbookEntry.created_at.desc(), GuestbookEntry.id.desc())
    if sort == "likes":
        likes = (
            select(func.count())
            .where(GuestbookLike.entry_id == GuestbookEntry.id)
            .correlate(GuestbookEntry)
            .scalar_subquery()
        )
        query = query.order_by(likes.desc(), *latest)
    else:
        query = query.order_by(*latest)
    return list(db.scalars(query.limit(limit).offset(offset)))


def like_counts(db: Session, entry_ids: list[int]) -> dict[int, int]:
    if not entry_ids:
        return {}
    rows = db.execute(
        select(GuestbookLike.entry_id, func.count())
        .where(GuestbookLike.entry_id.in_(entry_ids))
        .group_by(GuestbookLike.entry_id)
    )
    return {entry_id: count for entry_id, count in rows}


def liked_ids(db: Session, user_id: int, entry_ids: list[int]) -> set[int]:
    if not entry_ids:
        return set()
    return set(
        db.scalars(
            select(GuestbookLike.entry_id).where(
                GuestbookLike.user_id == user_id, GuestbookLike.entry_id.in_(entry_ids)
            )
        )
    )


def is_liked(db: Session, user_id: int, entry_id: int) -> bool:
    return db.get(GuestbookLike, (user_id, entry_id)) is not None


def add_like(db: Session, user_id: int, entry_id: int) -> None:
    db.add(GuestbookLike(user_id=user_id, entry_id=entry_id))


def remove_like(db: Session, user_id: int, entry_id: int) -> None:
    db.execute(delete(GuestbookLike).where(GuestbookLike.user_id == user_id, GuestbookLike.entry_id == entry_id))
