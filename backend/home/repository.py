from datetime import date, datetime
from typing import Literal

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session

from exhibitions.models import Exhibition
from likes.models import ExhibitionLike


def public_exhibitions(today: date, category: str | None) -> Select:
    """누구나 볼 수 있는 전시: 발행 + 전체 공개 + 기간이 끝나 자동 비공개되지 않음."""
    query = select(Exhibition).where(
        Exhibition.status == "published",
        Exhibition.visibility == "public",
        or_(
            Exhibition.auto_close_after_end.is_(False),
            Exhibition.end_date.is_(None),
            Exhibition.end_date >= today,
        ),
    )
    if category is not None:
        query = query.where(Exhibition.category == category)
    return query


def list_public(
    db: Session,
    today: date,
    since: datetime,
    category: str | None,
    sort: Literal["popular", "latest"],
    limit: int,
    offset: int,
    exclude_id: int | None = None,
    where: ColumnElement[bool] | None = None,
) -> tuple[int, list[Exhibition]]:
    """인기순: since 이후 받은 좋아요 수 → 전체 좋아요 수 → 최근 발행 순.
    최신순: 최근 발행 순.
    """
    query = public_exhibitions(today, category)
    if exclude_id is not None:
        query = query.where(Exhibition.id != exclude_id)
    if where is not None:
        query = query.where(where)
    total = db.scalar(select(func.count()).select_from(query.subquery()))

    latest = (Exhibition.published_at.desc(), Exhibition.id.desc())
    if sort == "popular":
        recent = (
            select(func.count())
            .where(ExhibitionLike.exhibition_id == Exhibition.id, ExhibitionLike.created_at >= since)
            .correlate(Exhibition)
            .scalar_subquery()
        )
        overall = (
            select(func.count())
            .where(ExhibitionLike.exhibition_id == Exhibition.id)
            .correlate(Exhibition)
            .scalar_subquery()
        )
        query = query.order_by(recent.desc(), overall.desc(), *latest)
    else:
        query = query.order_by(*latest)
    return total, list(db.scalars(query.limit(limit).offset(offset)))


def list_upcoming(db: Session, now: datetime, limit: int) -> list[Exhibition]:
    """오픈 예정 전시 (04): 전체 공개 + 오픈 전 포스터 공개. 오픈이 가까운 순."""
    return list(
        db.scalars(
            select(Exhibition)
            .where(
                Exhibition.status == "scheduled",
                Exhibition.visibility == "public",
                Exhibition.show_poster_before_open.is_(True),
                Exhibition.opens_at > now,
            )
            .order_by(Exhibition.opens_at, Exhibition.id)
            .limit(limit)
        )
    )
