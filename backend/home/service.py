from datetime import UTC, date, datetime, timedelta
from typing import Literal

from sqlalchemy.orm import Session

from exhibitions import repository as exhibition_repository
from exhibitions import service as exhibitions
from exhibitions.models import Exhibition
from exhibitions.options import CATEGORIES
from exhibitions.schemas import OwnerResponse
from home import repository
from home.schemas import (
    CategoriesResponse,
    CategoryItem,
    ExhibitionCard,
    ExhibitionListResponse,
    HomeResponse,
    UpcomingCard,
)
from likes import repository as likes
from users.models import User

# "인기"는 최근 이 기간 동안 받은 좋아요 수로 정한다.
POPULAR_WINDOW = timedelta(days=7)
HOME_POPULAR_SIZE = 10
HOME_UPCOMING_SIZE = 5


def popular_range() -> tuple[date, datetime]:
    """(오늘 한국 날짜, 인기 집계 시작 시각)"""
    now = datetime.now(UTC)
    return now.astimezone(exhibitions.KST).date(), now - POPULAR_WINDOW


def cards(db: Session, items: list[Exhibition], viewer: User | None) -> list[ExhibitionCard]:
    counts = likes.exhibition_like_counts(db, [e.id for e in items])
    return [
        ExhibitionCard(
            id=e.id,
            title=e.title,
            subtitle=e.subtitle,
            category=e.category,
            cover_image_url=e.cover_image.url if e.cover_image else None,
            start_date=e.start_date,
            end_date=e.end_date,
            owner=OwnerResponse.model_validate(e.owner),
            like_count=exhibitions.visible_like_count(e, viewer, counts.get(e.id, 0)),
            published_at=e.published_at,
        )
        for e in items
    ]


def home(db: Session, viewer: User | None) -> HomeResponse:
    today, since = popular_range()
    _, top = repository.list_public(db, today, since, None, "popular", HOME_POPULAR_SIZE + 1, 0)
    items = cards(db, top, viewer)
    upcoming = [
        UpcomingCard(
            id=e.id,
            title=e.title,
            category=e.category,
            cover_image_url=e.cover_image.url if e.cover_image else None,
            owner=OwnerResponse.model_validate(e.owner),
            opens_at=e.opens_at,
            waiting_count=exhibition_repository.count_alerts(db, e.id),
        )
        for e in repository.list_upcoming(db, datetime.now(UTC), HOME_UPCOMING_SIZE)
    ]
    return HomeResponse(featured=items[0] if items else None, popular=items[1:], upcoming=upcoming)


def list_public(
    db: Session,
    viewer: User | None,
    category: str | None,
    sort: Literal["popular", "latest"],
    limit: int,
    offset: int,
) -> ExhibitionListResponse:
    today, since = popular_range()
    total, items = repository.list_public(db, today, since, category, sort, limit, offset)
    return ExhibitionListResponse(total=total, items=cards(db, items, viewer))


def categories(db: Session) -> CategoriesResponse:
    today, since = popular_range()
    items = []
    for code, label in CATEGORIES.items():
        total, top = repository.list_public(db, today, since, code, "popular", 1, 0)
        cover = top[0].cover_image if top else None
        items.append(
            CategoryItem(
                code=code, label=label, cover_image_url=cover.url if cover else None, exhibition_count=total
            )
        )
    return CategoriesResponse(items=items)
