from datetime import UTC, date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from exhibitions.options import Category
from exhibitions.schemas import OwnerResponse


def _utc(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


class ExhibitionCard(BaseModel):
    """홈·카테고리·인기·최신 목록의 전시 카드."""

    id: int
    title: str | None
    subtitle: str | None
    category: Category | None
    cover_image_url: str | None
    start_date: date | None
    end_date: date | None
    owner: OwnerResponse
    like_count: int | None = Field(description="전체 좋아요 수. '좋아요 수 표시'가 꺼져 있으면 작가 본인이 아니면 null")
    published_at: Annotated[datetime | None, AfterValidator(_utc)]


class UpcomingCard(BaseModel):
    """오픈 예정 전시 카드 (04 "haneul · 7월 20일 오후 6시 오픈 · 이웃 214명 대기 중 · D-3")."""

    id: int
    title: str | None
    category: Category | None
    cover_image_url: str | None
    owner: OwnerResponse
    opens_at: Annotated[datetime, AfterValidator(_utc)] = Field(description="오픈 일시. D-day는 프론트에서 한국 시간으로 계산")
    waiting_count: int = Field(description="오픈 알림을 받기로 한 사람 수")


class HomeResponse(BaseModel):
    featured: ExhibitionCard | None = Field(
        description="이번 주의 추천 전시. 최근 7일 좋아요를 가장 많이 받은 전시. 공개 전시가 없으면 null"
    )
    popular: list[ExhibitionCard] = Field(description="지금 인기 있는 전시회 (추천 전시는 빼고)")
    upcoming: list[UpcomingCard] = Field(description="오픈 예정 전시. 오픈이 가까운 순으로 5개")


class ExhibitionListResponse(BaseModel):
    total: int
    items: list[ExhibitionCard]


class CategoryItem(BaseModel):
    code: Category
    label: str
    cover_image_url: str | None = Field(
        description="카테고리에서 가장 인기 있는 전시의 표지. 전시가 없으면 null (프론트 기본 그라데이션)"
    )
    exhibition_count: int


class CategoriesResponse(BaseModel):
    items: list[CategoryItem]
