from datetime import UTC, datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

NICKNAME_MAX = 20
BIO_MAX = 50


def _ensure_utc(value: datetime) -> datetime:
    # DB는 시간대 정보를 저장하지 않으므로 UTC로 복원한다.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _single_line(value: str) -> str:
    if any(not ch.isprintable() for ch in value):
        raise ValueError("줄바꿈이나 특수 제어 문자는 사용할 수 없습니다.")
    return value


Nickname = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=NICKNAME_MAX),
    AfterValidator(_single_line),
]
Bio = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=BIO_MAX),
    AfterValidator(_single_line),
]


class ProfileResponse(BaseModel):
    """다른 사람에게 보여도 되는 정보만 담는다."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    nickname: str
    bio: str | None
    profile_image_url: str | None


class UserResponse(ProfileResponse):
    """본인에게만 보여주는 정보."""

    email: str | None
    created_at: Annotated[datetime, AfterValidator(_ensure_utc)]


class UpdateMeRequest(BaseModel):
    """보낸 항목만 수정한다."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "nickname": "haneul",
                "bio": "여행과 일상을 기록하는 사진가",
                "profile_image_id": 1,
            }
        }
    )

    nickname: Nickname | None = Field(
        default=None, description=f"닉네임 (1~{NICKNAME_MAX}자)"
    )
    bio: Bio | None = Field(
        default=None, description=f"한 줄 소개 ({BIO_MAX}자 이하). 빈 문자열이나 null이면 삭제"
    )

    profile_image_id: int | None = Field(
        default=None,
        description="`POST /uploads/images`로 받은 이미지 id. null이면 프로필 사진 삭제",
    )

    @field_validator("nickname", mode="before")
    @classmethod
    def _nickname_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("닉네임을 입력해 주세요.")
        return value
