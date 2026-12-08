import re
from datetime import UTC, date, datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from exhibitions.options import Category, CoverStyle, Font, Layout, Status, Theme, Visibility
from music.schemas import TrackResponse


def _single_line(value: str) -> str:
    if any(not ch.isprintable() for ch in value):
        raise ValueError("줄바꿈이나 특수 제어 문자는 사용할 수 없습니다.")
    return value


def _http_url(value: str) -> str:
    # javascript: 같은 주소가 링크로 들어가지 않게 한다.
    if not re.match(r"https?://", value):
        raise ValueError("http 또는 https 주소만 사용할 수 있습니다.")
    return value


def _hex_color(value: str) -> str:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("색상은 #RRGGBB 형식으로 입력해 주세요.")
    return value.upper()


def _utc(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=UTC) if value and value.tzinfo is None else value


def _line(max_length: int, min_length: int = 0):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length),
        AfterValidator(_single_line),
    ]


UtcDateTime = Annotated[datetime, AfterValidator(_utc)]
HexColor = Annotated[str, AfterValidator(_hex_color)]


# ---------- 요청 ----------


class PlaceInput(BaseModel):
    """`GET /places/search` 결과 항목을 그대로 보내면 된다."""

    id: str | None = Field(default=None, max_length=30, description="카카오 장소 id")
    name: _line(100, 1)
    road_address: _line(200) = ""
    address: _line(200) = ""
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    map_url: Annotated[str, AfterValidator(_http_url)] | None = Field(default=None, max_length=255)


class BasicInfoRequest(BaseModel):
    """기본 정보 (C2). 보낸 항목만 바뀌고, null을 보내면 비운다."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "스물셋의 여름",
                "subtitle": "다시 오지 않을 계절의 기록",
                "category": "travel",
                "cover_image_id": 1,
                "start_date": "2024-07-01",
                "end_date": "2024-08-31",
                "place": {
                    "id": "8673831",
                    "name": "가나아트센터",
                    "road_address": "서울 종로구 평창30길 28",
                    "address": "서울 종로구 평창동 97",
                    "lat": 37.6123,
                    "lng": 126.9751,
                    "map_url": "http://place.map.kakao.com/8673831",
                },
                "description": "다시는 돌아오지 않을 스물셋의 여름.",
            }
        }
    )

    title: _line(60, 1) | None = None
    subtitle: _line(100) | None = None
    category: Category | None = Field(
        default=None,
        description="travel 여행 · daily 일상 · landscape 풍경 · portrait 인물 · "
        "film 필름사진 · music 음악 · art 전시·예술 · etc 기타",
    )
    cover_image_id: int | None = Field(default=None, description="`POST /uploads/images`로 받은 id")
    start_date: date | None = None
    end_date: date | None = None
    place: PlaceInput | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None


class DesignRequest(BaseModel):
    """전시관 꾸미기 (C3, C4). 보낸 항목만 바뀐다."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "theme": "warm_beige",
                "layout": "wall",
                "background_color": "#F5F0E8",
                "accent_color": "#8B6F4E",
                "font": "serif",
                "cover_style": "image_title",
                "music_track_id": 1,
                "music_autoplay": True,
            }
        }
    )

    theme: Theme | None = None
    layout: Layout | None = Field(default=None, description="선택 사항 (C3에서 빠짐). 프론트가 기본 배치를 정함")
    background_color: HexColor | None = None
    accent_color: HexColor | None = None
    font: Font | None = None
    cover_style: CoverStyle | None = None
    music_track_id: int | None = Field(default=None, description="null이면 음악 없음")
    music_autoplay: bool | None = Field(default=None, description="관람 시 자동 재생")

    @field_validator("music_autoplay", mode="before")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("true 또는 false로 입력해 주세요.")
        return value


class SettingsRequest(BaseModel):
    """공개 설정 (D6). 보낸 항목만 바뀐다."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "visibility": "public",
                "allow_guestbook": True,
                "show_like_count": True,
                "allow_artwork_comments": True,
                "allow_save_share": False,
                "auto_close_after_end": True,
            }
        }
    )

    visibility: Visibility | None = Field(
        default=None,
        description="public 전체 공개 · followers 이웃 공개 · link 링크 공개 · private 나만 보기",
    )
    allow_guestbook: bool | None = None
    show_like_count: bool | None = None
    allow_artwork_comments: bool | None = None
    allow_save_share: bool | None = None
    auto_close_after_end: bool | None = None
    show_live_viewers: bool | None = Field(default=None, description="실시간 관람자 수 표시 (10-1, E4)")

    @field_validator("*", mode="before")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("값을 입력해 주세요.")
        return value


# ---------- 응답 ----------


class OwnerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    nickname: str
    profile_image_url: str | None


class PlaceResponse(BaseModel):
    id: str | None
    name: str
    road_address: str
    address: str
    lat: float | None
    lng: float | None
    map_url: str | None


class DesignResponse(BaseModel):
    theme: Theme | None
    layout: Layout | None
    background_color: str | None
    accent_color: str | None
    font: Font | None
    cover_style: CoverStyle | None
    music: TrackResponse | None
    music_autoplay: bool


class SettingsResponse(BaseModel):
    visibility: Visibility
    allow_guestbook: bool
    show_like_count: bool
    allow_artwork_comments: bool
    allow_save_share: bool
    auto_close_after_end: bool
    show_live_viewers: bool


class StatsResponse(BaseModel):
    view_count: int = Field(description="조회수")
    like_count: int | None = Field(
        description="좋아요 수. '좋아요 수 표시'가 꺼져 있으면 작가 본인이 아니면 null"
    )
    is_liked: bool = Field(description="내가 좋아요를 눌렀는지. 로그인 안 했으면 false")
    guestbook_count: int = Field(description="방명록 글 수. '방명록 허용'이 꺼져 있으면 작가 본인이 아니면 0")
    live_viewer_count: int | None = Field(
        description="지금 관람 중인 사람 수. '실시간 관람자 수 표시'가 꺼져 있으면 작가 본인이 아니면 null"
    )


class OpeningResponse(BaseModel):
    """오픈 예정 전시 (E3). status가 scheduled일 때만 있다."""

    opens_at: UtcDateTime = Field(description="오픈 일시. D-day는 프론트에서 한국 시간으로 계산")
    notify_followers: bool = Field(description="오픈 시각에 이웃에게 알림")
    show_poster_before_open: bool = Field(description="오픈 전에 포스터와 D-day를 보여줄지")
    waiting_count: int = Field(description="오픈 알림을 받기로 한 사람 수 (\"214명이 오픈을 기다리고 있어요\")")
    is_waiting: bool = Field(description="내가 오픈 알림을 받기로 했는지")


class ExhibitionResponse(BaseModel):
    id: int
    status: Status
    is_owner: bool = Field(description="보는 사람이 작가 본인인지 (관리 버튼 표시용)")
    is_closed: bool = Field(description="전시 기간이 끝나 자동 비공개된 상태인지")
    title: str | None
    subtitle: str | None
    category: Category | None
    cover_image_id: int | None
    cover_image_url: str | None
    start_date: date | None
    end_date: date | None
    place: PlaceResponse | None
    description: str | None
    design: DesignResponse
    settings: SettingsResponse
    stats: StatsResponse
    artwork_count: int = Field(description="작품 수 (E3 \"작품 12점\")")
    opening: OpeningResponse | None = Field(description="오픈 예약 정보. 오픈 예정(scheduled)일 때만 있음")
    share_slug: str | None = Field(description="공유 링크용. 발행 후 생김 (예: /e/{share_slug})")
    owner: OwnerResponse
    published_at: UtcDateTime | None
    created_at: UtcDateTime
    updated_at: UtcDateTime


class ExhibitionSummary(BaseModel):
    """내 전시회 목록 (C1) 항목."""

    id: int
    status: Status
    visibility: Visibility
    title: str | None
    cover_image_url: str | None
    start_date: date | None
    end_date: date | None
    artwork_count: int = Field(description="작품 수 (\"작품 12점\")")
    view_count: int
    like_count: int
    updated_at: UtcDateTime


class AuthorExhibitionItem(BaseModel):
    """작가 프로필(13)과 '작가의 다른 전시회'(10-3) 카드."""

    id: int
    title: str | None
    category: Category | None
    cover_image_url: str | None
    start_date: date | None
    end_date: date | None
    like_count: int | None = Field(description="'좋아요 수 표시'가 꺼져 있으면 작가 본인이 아니면 null")
    published_at: UtcDateTime | None


class AuthorExhibitionsResponse(BaseModel):
    total: int
    items: list[AuthorExhibitionItem]


class StatusCounts(BaseModel):
    all: int
    published: int
    draft: int
    scheduled: int = Field(description="오픈 예정")


class MyExhibitionsResponse(BaseModel):
    counts: StatusCounts
    items: list[ExhibitionSummary]


class PublishCheck(BaseModel):
    key: Literal["basic_info", "design", "artworks"]
    label: str
    done: bool
    missing: list[str] = Field(description="아직 입력하지 않은 항목의 필드 이름")


class PublishCheckResponse(BaseModel):
    ready: bool
    artwork_count: int = Field(description="등록한 작품 수 (\"작품 12점 등록 완료\")")
    checks: list[PublishCheck]


class ScheduleRequest(BaseModel):
    """오픈 예약 (E4)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "opens_at": "2026-12-20T18:00:00+09:00",
                "notify_followers": True,
                "show_poster_before_open": True,
                "show_live_viewers": True,
            }
        }
    )

    opens_at: datetime = Field(
        description="오픈 일시. 시간대가 없으면 한국 시간으로 봅니다. 지금부터 1분 뒤 ~ 1년 안"
    )
    notify_followers: bool = Field(default=True, description="오픈 시각에 이웃에게 알림")
    show_poster_before_open: bool = Field(default=True, description="오픈 전에 포스터와 D-day 공개")
    show_live_viewers: bool = Field(default=True, description="오픈 당일 '지금 N명 관람 중' 표시")


class OpenAlertResponse(BaseModel):
    is_waiting: bool = Field(description="내가 오픈 알림을 받기로 했는지")
    waiting_count: int = Field(description="오픈을 기다리는 사람 수")
