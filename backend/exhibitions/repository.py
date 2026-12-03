from sqlalchemy import func, select
from sqlalchemy.orm import Session

from exhibitions.models import Exhibition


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
