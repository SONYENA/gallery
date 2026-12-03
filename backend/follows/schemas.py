from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class FollowResponse(BaseModel):
    """이웃 추가·취소 결과. 버튼 상태와 숫자를 바로 바꿀 수 있게 돌려준다."""

    user_id: int
    is_following: bool = Field(description="내가 이 사람을 이웃으로 추가했는지")
    follower_count: int = Field(description="이 사람을 이웃으로 추가한 사람 수")


class FollowUser(BaseModel):
    id: int
    username: str
    nickname: str
    bio: str | None
    profile_image_url: str | None
    is_following: bool = Field(description="내가 이 사람을 이웃으로 추가했는지 (맞이웃 버튼용)")
    is_me: bool = Field(description="목록에 나온 사람이 나인지 (버튼 숨김용)")
    followed_at: Annotated[datetime, AfterValidator(_utc)] = Field(description="이웃이 된 시각")


class FollowListResponse(BaseModel):
    total: int
    items: list[FollowUser]
