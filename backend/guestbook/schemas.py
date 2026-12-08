from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from exhibitions.schemas import OwnerResponse

CONTENT_MAX = 300


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _no_control_chars(value: str) -> str:
    # 줄바꿈은 허용하고, 그 밖의 보이지 않는 제어 문자는 막는다.
    if any(not ch.isprintable() and ch != "\n" for ch in value):
        raise ValueError("특수 제어 문자는 사용할 수 없습니다.")
    return value


Content = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=CONTENT_MAX),
    AfterValidator(_no_control_chars),
]


class GuestbookCreateRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"content": "사진 한 장 한 장이 모두 여름의 온도를 담고 있는 것 같아요."}}
    )

    content: Content = Field(description=f"1~{CONTENT_MAX}자")


class GuestbookUpdateRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"content": "수정한 방명록이에요."}})

    content: Content = Field(description=f"1~{CONTENT_MAX}자")


class GuestbookEntryResponse(BaseModel):
    id: int
    exhibition_id: int
    author: OwnerResponse
    content: str
    like_count: int | None = Field(
        description="좋아요 수. 전시회의 '좋아요 수 표시'가 꺼져 있으면 작가 본인이 아니면 null"
    )
    is_liked: bool = Field(description="내가 좋아요를 눌렀는지")
    can_delete: bool = Field(description="내가 지울 수 있는지 (글쓴이 또는 전시 작가)")
    can_edit: bool = Field(description="내가 쓴 글인지 (수정 메뉴)")
    created_at: Annotated[datetime, AfterValidator(_utc)] = Field(description="'2시간 전' 표시는 프론트에서 계산")
    edited_at: Annotated[datetime | None, AfterValidator(lambda v: _utc(v) if v else v)] = Field(
        description="수정한 시각. 수정하지 않았으면 null"
    )


class GuestbookListResponse(BaseModel):
    total: int = Field(description="방명록 글 수 (\"방명록 327\")")
    items: list[GuestbookEntryResponse]
