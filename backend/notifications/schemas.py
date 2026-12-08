from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from exhibitions.schemas import OwnerResponse
from notifications.types import Category, NotificationType


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class NotificationExhibition(BaseModel):
    id: int
    title: str | None
    cover_image_url: str | None


class NotificationArtwork(BaseModel):
    id: int
    title: str | None
    image_url: str


class NotificationResponse(BaseModel):
    id: int
    type: NotificationType
    category: Category = Field(description="필터 칩: exhibition 전시 · like 좋아요 · guestbook 방명록 · follow 이웃 · comment 작품 댓글")
    message: str = Field(description="화면에 보여줄 문구 (\"mina님의 전시 도시의 빛이 오픈했어요\")")
    actor: OwnerResponse | None = Field(description="알림을 만든 사람 (프로필 사진, 굵게 표시할 이름)")
    others_count: int = Field(description="actor 말고 더 있는 사람 수 (\"soo님 외 3명\"의 3)")
    exhibition: NotificationExhibition | None = Field(description="눌렀을 때 갈 전시회")
    artwork: NotificationArtwork | None = Field(description="눌렀을 때 갈 작품")
    preview: str | None = Field(description="방명록·댓글 내용 앞부분")
    is_read: bool
    created_at: Annotated[datetime, AfterValidator(_utc)] = Field(description="'방금', '10분 전' 표시는 프론트에서 계산")


class NotificationListResponse(BaseModel):
    unread_count: int = Field(description="안 읽은 알림 수 (전체)")
    total: int
    items: list[NotificationResponse]


class UnreadCountResponse(BaseModel):
    unread_count: int = Field(description="알림 종 아이콘의 빨간 점 표시용")
