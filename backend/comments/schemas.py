from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from exhibitions.schemas import OwnerResponse

CONTENT_MAX = 300


def _utc(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


def _no_control_chars(value: str) -> str:
    if any(not ch.isprintable() and ch != "\n" for ch in value):
        raise ValueError("특수 제어 문자는 사용할 수 없습니다.")
    return value


Content = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=CONTENT_MAX),
    AfterValidator(_no_control_chars),
]
UtcDateTime = Annotated[datetime, AfterValidator(_utc)]


class CommentCreateRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"content": "이 골목 사진 너무 좋아요. 필름 색감이 따뜻해요."}}
    )

    content: Content = Field(description=f"1~{CONTENT_MAX}자")
    parent_id: int | None = Field(
        default=None,
        description="답글이면 답글을 다는 댓글 id. 답글에 답글을 달면 같은 댓글 아래 답글로 붙습니다 (한 단계).",
    )


class CommentUpdateRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"content": "수정한 댓글이에요."}})

    content: Content = Field(description=f"1~{CONTENT_MAX}자")


class CommentResponse(BaseModel):
    id: int
    artwork_id: int
    parent_id: int | None = Field(description="답글이면 원래 댓글 id")
    is_deleted: bool = Field(description="true면 '삭제된 댓글입니다'로 표시 (답글이 남아 있는 경우)")
    author: OwnerResponse | None = Field(description="삭제된 댓글이면 null")
    is_artist: bool = Field(description="작가가 쓴 댓글인지 ('작가' 배지)")
    content: str | None = Field(description="삭제된 댓글이면 null")
    like_count: int | None = Field(
        description="좋아요 수. 전시회의 '좋아요 수 표시'가 꺼져 있으면 작가 본인이 아니면 null"
    )
    is_liked: bool
    reply_count: int = Field(description="답글 수 ('답글 2개 보기'). 답글 자신은 0")
    can_edit: bool = Field(description="내가 쓴 댓글인지 (수정 메뉴)")
    can_delete: bool = Field(description="내가 지울 수 있는지 (글쓴이 또는 전시 작가)")
    created_at: UtcDateTime
    edited_at: UtcDateTime | None = Field(description="수정한 시각. 수정하지 않았으면 null")


class CommentListResponse(BaseModel):
    comment_count: int = Field(description="답글을 포함한 전체 댓글 수 (\"댓글 28\")")
    total: int = Field(description="최상위 댓글 수 (페이지 넘김용)")
    items: list[CommentResponse]


class ReplyListResponse(BaseModel):
    total: int
    items: list[CommentResponse]
