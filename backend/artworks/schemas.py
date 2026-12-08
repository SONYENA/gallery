from datetime import UTC, date, datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from artworks.options import MAX_TAGS, CaptionPosition, DisplaySize, Frame, Mat


def _single_line(value: str) -> str:
    if any(not ch.isprintable() for ch in value):
        raise ValueError("줄바꿈이나 특수 제어 문자는 사용할 수 없습니다.")
    return value


def _year(value: int) -> int:
    if not 1000 <= value <= date.today().year + 1:
        raise ValueError("제작 연도를 확인해 주세요.")
    return value


def _tag(value: str) -> str:
    # "#바다", " 바다 " 모두 "바다"로 저장한다.
    value = value.strip().lstrip("#").strip().lower()
    if not value:
        raise ValueError("태그를 입력해 주세요.")
    if len(value) > 20:
        raise ValueError("태그는 20자 이하로 입력해 주세요.")
    if any(ch.isspace() or ch == "#" or not ch.isprintable() for ch in value):
        raise ValueError("태그에는 띄어쓰기와 #을 쓸 수 없습니다.")
    return value


def _unique_tags(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


# 비워 둘 수 있다. 빈 글자는 null로 저장한다.
Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=60),
    AfterValidator(_single_line),
]
Medium = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=50), AfterValidator(_single_line)
]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Year = Annotated[int, AfterValidator(_year)]
SizeCm = Annotated[float, Field(gt=0, le=100000)]
Tags = Annotated[
    list[Annotated[str, AfterValidator(_tag)]],
    Field(max_length=MAX_TAGS),
    AfterValidator(_unique_tags),
]


# ---------- 요청 ----------


class ArtworkCreateRequest(BaseModel):
    """작품 추가 (D2)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "image_id": 1,
                "title": "바다의 오후",
                "description": "수평선 위로 부서지던 오후의 빛.",
                "year": 2024,
                "medium": "디지털 사진",
                "width_cm": 60,
                "height_cm": 40,
                "tags": ["바다", "여름", "노을"],
            }
        }
    )

    image_id: int = Field(description="`POST /uploads/images`로 받은 id")
    title: Title | None = Field(default=None, description="비워 두면 제목 없음 (관람 화면에서는 '무제')")
    description: Description | None = None
    year: Year | None = Field(default=None, description="제작 연도")
    medium: Medium | None = Field(default=None, description="기법 / 재료")
    width_cm: SizeCm | None = None
    height_cm: SizeCm | None = None
    tags: Tags = Field(default=[], description=f"최대 {MAX_TAGS}개. # 없이 보내도 됨")


class ArtworkUpdateRequest(BaseModel):
    """작품 정보 수정. 보낸 항목만 바뀌고, null을 보내면 비운다 (사진·태그는 비울 수 없음)."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"title": "바다의 오후", "tags": ["바다", "여름"]}}
    )

    image_id: int | None = None
    title: Title | None = None
    description: Description | None = None
    year: Year | None = None
    medium: Medium | None = None
    width_cm: SizeCm | None = None
    height_cm: SizeCm | None = None
    tags: Tags | None = None

    @field_validator("image_id", "tags", mode="before")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("비울 수 없는 항목입니다.")
        return value


class ArtworkStyleRequest(BaseModel):
    """작품 꾸미기 (D3). 보낸 항목만 바뀐다."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "frame": "wood",
                "mat": "normal",
                "caption_position": "bottom",
                "display_size": "medium",
                "spotlight": True,
            }
        }
    )

    frame: Frame | None = Field(default=None, description="none 없음 · black 블랙 · wood 우드 · gold 골드")
    mat: Mat | None = Field(default=None, description="매트 여백: none 없음 · narrow 좁게 · normal 보통 · wide 넓게")
    caption_position: CaptionPosition | None = Field(
        default=None, description="캡션 위치: bottom 하단 · right 우측 · hidden 숨김"
    )
    display_size: DisplaySize | None = Field(
        default=None, description="작품 크기: small 작게 · medium 보통 · large 크게"
    )
    spotlight: bool | None = Field(default=None, description="스포트라이트 조명")

    @field_validator("*", mode="before")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("값을 입력해 주세요.")
        return value


class ArtworkBulkCreateRequest(BaseModel):
    """사진 여러 장 한번에 추가 (D1). 사진마다 제목 없는 작품이 하나씩 생긴다."""

    model_config = ConfigDict(json_schema_extra={"example": {"image_ids": [1, 2, 3]}})

    image_ids: list[int] = Field(
        min_length=1, max_length=30, description="`POST /uploads/images`로 받은 id들. 이 순서대로 맨 뒤에 붙는다"
    )


class ArtworkImportRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"artwork_ids": [1, 2]}})

    artwork_ids: list[int] = Field(
        min_length=1, max_length=50, description="`GET /users/me/artworks`에서 고른 작품 id"
    )


# ---------- 응답 ----------


class ArtworkImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    width: int
    height: int


class ArtworkStyleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    frame: Frame
    mat: Mat
    caption_position: CaptionPosition
    display_size: DisplaySize
    spotlight: bool


class ArtworkResponse(BaseModel):
    id: int
    exhibition_id: int
    position: int = Field(description="전시 안에서의 순서 (1부터). \"01 바다의 오후\"의 번호")
    image: ArtworkImageResponse
    title: str | None = Field(description="제목이 없으면 null (관람 화면에서는 '무제')")
    description: str | None
    year: int | None
    medium: str | None
    width_cm: float | None
    height_cm: float | None
    tags: list[str]
    style: ArtworkStyleResponse
    like_count: int | None = Field(
        description="좋아요 수. 전시회의 '좋아요 수 표시'가 꺼져 있으면 작가 본인이 아니면 null"
    )
    is_liked: bool = Field(description="내가 좋아요를 눌렀는지. 로그인 안 했으면 false")
    comment_count: int = Field(
        description="댓글 수 (답글 포함). '작품 댓글 허용'이 꺼져 있으면 작가 본인이 아니면 0"
    )
    created_at: Annotated[datetime, AfterValidator(_utc)]
    updated_at: Annotated[datetime, AfterValidator(_utc)]


class ArtworkListResponse(BaseModel):
    items: list[ArtworkResponse]


class MyArtworkItem(BaseModel):
    """내 작품 불러오기 (D4-2) 목록 항목."""

    id: int
    title: str | None
    image_url: str
    year: int | None
    medium: str | None
    exhibition_id: int
    exhibition_title: str | None


class MyArtworksResponse(BaseModel):
    items: list[MyArtworkItem]
