import secrets
from datetime import UTC, date, datetime, timedelta, timezone

from fastapi import status
from sqlalchemy.orm import Session

from core.exceptions import AppError, FieldError
from artworks import repository as artworks
from exhibitions import repository
from exhibitions.models import Exhibition
from exhibitions.schemas import (
    AuthorExhibitionItem,
    AuthorExhibitionsResponse,
    BasicInfoRequest,
    DesignRequest,
    DesignResponse,
    ExhibitionResponse,
    ExhibitionSummary,
    MyExhibitionsResponse,
    OpeningResponse,
    OwnerResponse,
    PlaceResponse,
    PublishCheck,
    PublishCheckResponse,
    SettingsRequest,
    SettingsResponse,
    StatsResponse,
    StatusCounts,
)
from follows.repository import is_following
from guestbook import repository as guestbook
from likes import repository as likes
from music import repository as music_repository
from music.schemas import TrackResponse
from uploads.service import get_owned_image
from users.models import User

# 한국 서비스이므로 "전시 종료일이 지났는지"는 한국 날짜로 판단한다. (한국은 서머타임이 없다)
KST = timezone(timedelta(hours=9))

# 발행 전 확인 (D6). 필드 이름 → 안내 문구
REQUIRED_BASIC = {
    "title": "전시회 제목을 입력해 주세요.",
    "category": "카테고리를 선택해 주세요.",
    "cover_image_id": "대표 이미지를 선택해 주세요.",
}
# 레이아웃 선택은 디자인(C3)에서 빠져서 필수가 아니다. 보내면 저장만 한다.
REQUIRED_DESIGN = {
    "theme": "테마를 선택해 주세요.",
}


def _today() -> date:
    return datetime.now(KST).date()


def _not_found() -> AppError:
    # 남의 비공개 전시가 "있다"는 사실도 드러나지 않도록 권한이 없어도 404로 응답한다.
    return AppError(status.HTTP_404_NOT_FOUND, "EXHIBITION_NOT_FOUND", "전시회를 찾을 수 없습니다.")


def is_closed(exhibition: Exhibition) -> bool:
    return bool(
        exhibition.auto_close_after_end
        and exhibition.end_date is not None
        and exhibition.end_date < _today()
    )


def _can_view(
    db: Session, exhibition: Exhibition, viewer: User | None, via_link: bool, allow_teaser: bool = False
) -> bool:
    """allow_teaser: 오픈 예정 전시의 포스터 화면(E3)을 보여줄지. 작품·방명록 등은 오픈 전에는 막는다."""
    if viewer is not None and viewer.id == exhibition.owner_id:
        return True
    if is_closed(exhibition):
        return False
    if exhibition.status == "scheduled":
        if not (allow_teaser and exhibition.show_poster_before_open):
            return False
    elif exhibition.status != "published":
        return False
    match exhibition.visibility:
        case "public":
            return True
        case "link":
            # id는 순서대로 매겨져 추측할 수 있으므로, 공유 링크(slug)로 들어온 경우만 허용한다.
            return via_link
        case "followers":
            return viewer is not None and is_following(db, viewer.id, exhibition.owner_id)
        case _:
            return False


def get_owned(db: Session, exhibition_id: int, user: User) -> Exhibition:
    exhibition = repository.get(db, exhibition_id)
    if exhibition is None or exhibition.owner_id != user.id:
        raise _not_found()
    return exhibition


def get_viewable(
    db: Session,
    exhibition_id: int,
    viewer: User | None,
    share_slug: str | None = None,
    *,
    allow_teaser: bool = False,
) -> Exhibition:
    """share_slug: 링크 공개 전시를 공유 링크로 들어온 사람이 작품·좋아요 API를 쓸 때 함께 보낸다."""
    exhibition = repository.get(db, exhibition_id)
    via_link = (
        exhibition is not None
        and share_slug is not None
        and exhibition.share_slug is not None
        and secrets.compare_digest(exhibition.share_slug, share_slug)
    )
    if exhibition is None or not _can_view(db, exhibition, viewer, via_link, allow_teaser):
        raise _not_found()
    return exhibition


def get_by_slug(db: Session, slug: str, viewer: User | None, *, allow_teaser: bool = False) -> Exhibition:
    exhibition = repository.get_by_slug(db, slug)
    if exhibition is None or not _can_view(db, exhibition, viewer, True, allow_teaser):
        raise _not_found()
    return exhibition


# ---------- 응답 만들기 ----------


def visible_like_count(exhibition: Exhibition, viewer: User | None, count: int) -> int | None:
    """'좋아요 수 표시'를 끈 전시회는 작가 본인에게만 숫자를 보여준다."""
    if exhibition.show_like_count or (viewer is not None and viewer.id == exhibition.owner_id):
        return count
    return None


def guestbook_count(db: Session, exhibition: Exhibition, viewer: User | None) -> int:
    """'방명록 허용'을 끄면 작가 본인만 기존 글을 볼 수 있다 (guestbook.service.is_visible과 같은 규칙)."""
    if exhibition.allow_guestbook or (viewer is not None and viewer.id == exhibition.owner_id):
        return guestbook.count_by_exhibition(db, exhibition.id)
    return 0


def live_viewer_count(db: Session, exhibition: Exhibition, viewer: User | None) -> int | None:
    """지금 관람 중인 사람 수 (likes.service.visible_live_count와 같은 규칙)."""
    if not (exhibition.show_live_viewers or (viewer is not None and viewer.id == exhibition.owner_id)):
        return None
    return likes.count_present(db, exhibition.id, datetime.now(UTC) - timedelta(minutes=1))


def to_response(db: Session, exhibition: Exhibition, viewer: User | None) -> ExhibitionResponse:
    e = exhibition
    like_count = likes.exhibition_like_counts(db, [e.id]).get(e.id, 0)
    place = None
    if e.place_name:
        place = PlaceResponse(
            id=e.place_kakao_id,
            name=e.place_name,
            road_address=e.place_road_address or "",
            address=e.place_address or "",
            lat=e.place_lat,
            lng=e.place_lng,
            map_url=e.place_map_url,
        )
    return ExhibitionResponse(
        id=e.id,
        status=e.status,
        is_owner=viewer is not None and viewer.id == e.owner_id,
        is_closed=is_closed(e),
        title=e.title,
        subtitle=e.subtitle,
        category=e.category,
        cover_image_id=e.cover_image_id,
        cover_image_url=e.cover_image.url if e.cover_image else None,
        start_date=e.start_date,
        end_date=e.end_date,
        place=place,
        description=e.description,
        design=DesignResponse(
            theme=e.theme,
            layout=e.layout,
            background_color=e.background_color,
            accent_color=e.accent_color,
            font=e.font,
            cover_style=e.cover_style,
            music=TrackResponse.model_validate(e.music_track) if e.music_track else None,
            music_autoplay=e.music_autoplay,
        ),
        settings=SettingsResponse(
            visibility=e.visibility,
            allow_guestbook=e.allow_guestbook,
            show_like_count=e.show_like_count,
            allow_artwork_comments=e.allow_artwork_comments,
            allow_save_share=e.allow_save_share,
            auto_close_after_end=e.auto_close_after_end,
            show_live_viewers=e.show_live_viewers,
        ),
        stats=StatsResponse(
            view_count=e.view_count,
            like_count=visible_like_count(e, viewer, like_count),
            is_liked=viewer is not None and likes.exhibition_liked(db, viewer.id, e.id),
            guestbook_count=guestbook_count(db, e, viewer),
            live_viewer_count=live_viewer_count(db, e, viewer),
        ),
        artwork_count=artworks.count_by_exhibition(db, e.id),
        opening=OpeningResponse(
            opens_at=e.opens_at,
            notify_followers=e.notify_followers_on_open,
            show_poster_before_open=e.show_poster_before_open,
            waiting_count=repository.count_alerts(db, e.id),
            is_waiting=viewer is not None and repository.has_alert(db, viewer.id, e.id),
        )
        if e.status == "scheduled"
        else None,
        share_slug=e.share_slug,
        owner=OwnerResponse.model_validate(e.owner),
        published_at=e.published_at,
        created_at=e.created_at,
        updated_at=e.updated_at,
    )


def _author_scope(db: Session, owner_id: int, viewer: User | None) -> tuple[list[str] | None, date | None]:
    """작가 프로필에서 보는 사람에게 보여줄 전시의 범위 (_can_view와 같은 규칙).

    링크 공개는 공유 링크를 받은 사람만 보게 하려는 것이므로 목록에 넣지 않는다.
    """
    if viewer is not None and viewer.id == owner_id:
        return None, None
    visibilities = ["public"]
    if viewer is not None and is_following(db, viewer.id, owner_id):
        visibilities.append("followers")
    return visibilities, _today()


def count_by_author(db: Session, owner_id: int, viewer: User | None) -> int:
    visibilities, open_on = _author_scope(db, owner_id, viewer)
    return repository.count_published_by_owner(db, owner_id, visibilities, open_on)


def list_by_author(
    db: Session, owner_id: int, viewer: User | None, exclude_id: int | None, limit: int, offset: int
) -> AuthorExhibitionsResponse:
    visibilities, open_on = _author_scope(db, owner_id, viewer)
    total, exhibitions = repository.list_published_by_owner(
        db, owner_id, visibilities, open_on, exclude_id, limit, offset
    )
    like_counts = likes.exhibition_like_counts(db, [e.id for e in exhibitions])
    return AuthorExhibitionsResponse(
        total=total,
        items=[
            AuthorExhibitionItem(
                id=e.id,
                title=e.title,
                category=e.category,
                cover_image_url=e.cover_image.url if e.cover_image else None,
                start_date=e.start_date,
                end_date=e.end_date,
                like_count=visible_like_count(e, viewer, like_counts.get(e.id, 0)),
                published_at=e.published_at,
            )
            for e in exhibitions
        ],
    )


def list_mine(db: Session, user: User, status_filter: str | None) -> MyExhibitionsResponse:
    counts = repository.count_by_status(db, user.id)
    published, draft = counts.get("published", 0), counts.get("draft", 0)
    scheduled = counts.get("scheduled", 0)
    exhibitions = repository.list_by_owner(db, user.id, status_filter)
    like_counts = likes.exhibition_like_counts(db, [e.id for e in exhibitions])
    artwork_counts = artworks.counts_by_exhibitions(db, [e.id for e in exhibitions])
    return MyExhibitionsResponse(
        counts=StatusCounts(
            all=published + draft + scheduled, published=published, draft=draft, scheduled=scheduled
        ),
        items=[
            ExhibitionSummary(
                id=e.id,
                status=e.status,
                visibility=e.visibility,
                title=e.title,
                cover_image_url=e.cover_image.url if e.cover_image else None,
                start_date=e.start_date,
                end_date=e.end_date,
                artwork_count=artwork_counts.get(e.id, 0),
                view_count=e.view_count,
                like_count=like_counts.get(e.id, 0),
                updated_at=e.updated_at,
            )
            for e in exhibitions
        ],
    )


# ---------- 발행 전 확인 ----------


def _missing(exhibition: Exhibition, required: dict[str, str]) -> list[str]:
    return [field for field in required if getattr(exhibition, field) is None]


ARTWORKS_MESSAGE = "작품을 1점 이상 등록해 주세요."


def publish_check(db: Session, exhibition: Exhibition) -> PublishCheckResponse:
    basic = _missing(exhibition, REQUIRED_BASIC)
    design = _missing(exhibition, REQUIRED_DESIGN)
    artwork_count = artworks.count_by_exhibition(db, exhibition.id)
    checks = [
        PublishCheck(key="basic_info", label="기본 정보 입력", done=not basic, missing=basic),
        PublishCheck(key="design", label="전시관 꾸미기", done=not design, missing=design),
        PublishCheck(
            key="artworks",
            label=f"작품 {artwork_count}점 등록",
            done=artwork_count > 0,
            missing=[] if artwork_count else ["artworks"],
        ),
    ]
    return PublishCheckResponse(
        ready=all(c.done for c in checks), artwork_count=artwork_count, checks=checks
    )


def _ensure_publishable(db: Session, exhibition: Exhibition) -> None:
    missing = _missing(exhibition, REQUIRED_BASIC) + _missing(exhibition, REQUIRED_DESIGN)
    if artworks.count_by_exhibition(db, exhibition.id) == 0:
        missing.append("artworks")
    if not missing:
        return
    messages = REQUIRED_BASIC | REQUIRED_DESIGN | {"artworks": ARTWORKS_MESSAGE}
    raise AppError(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "EXHIBITION_NOT_READY",
        "발행하려면 필수 항목을 모두 입력해 주세요.",
        errors=[FieldError(field=f, message=messages[f]) for f in missing],
    )


def _validate_dates(exhibition: Exhibition) -> None:
    if exhibition.start_date and exhibition.end_date and exhibition.end_date < exhibition.start_date:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "INVALID_PERIOD",
            "종료일은 시작일보다 빠를 수 없습니다.",
            field="end_date",
        )


def _save(db: Session, exhibition: Exhibition) -> Exhibition:
    """수정 내용을 검사하고 저장한다. 문제가 있으면 수정 전으로 되돌린다."""
    try:
        _validate_dates(exhibition)
        # 이미 발행한 전시에서 필수 항목을 지우면 화면이 깨지므로 막는다.
        if exhibition.status in ("published", "scheduled"):
            _ensure_publishable(db, exhibition)
    except AppError:
        db.rollback()
        raise
    db.commit()
    return exhibition


# ---------- 생성·수정 ----------


def create(db: Session, user: User) -> Exhibition:
    exhibition = Exhibition(owner_id=user.id, status="draft")
    db.add(exhibition)
    db.commit()
    return exhibition


def update_basic(db: Session, user: User, exhibition: Exhibition, data: BasicInfoRequest) -> Exhibition:
    fields = data.model_fields_set
    for name in ("title", "subtitle", "category", "start_date", "end_date", "description"):
        if name in fields:
            setattr(exhibition, name, getattr(data, name) or None)
    if "cover_image_id" in fields:
        exhibition.cover_image = (
            None
            if data.cover_image_id is None
            else get_owned_image(db, data.cover_image_id, user.id, "cover_image_id")
        )
    if "place" in fields:
        place = data.place
        exhibition.place_kakao_id = place.id if place else None
        exhibition.place_name = place.name if place else None
        exhibition.place_road_address = place.road_address if place else None
        exhibition.place_address = place.address if place else None
        exhibition.place_lat = place.lat if place else None
        exhibition.place_lng = place.lng if place else None
        exhibition.place_map_url = place.map_url if place else None
    return _save(db, exhibition)


def update_design(db: Session, exhibition: Exhibition, data: DesignRequest) -> Exhibition:
    fields = data.model_fields_set
    for name in ("theme", "layout", "background_color", "accent_color", "font", "cover_style", "music_autoplay"):
        if name in fields:
            setattr(exhibition, name, getattr(data, name))
    if "music_track_id" in fields:
        if data.music_track_id is None:
            exhibition.music_track = None
        else:
            track = music_repository.get_active(db, data.music_track_id)
            if track is None:
                db.rollback()
                raise AppError(
                    status.HTTP_422_UNPROCESSABLE_CONTENT,
                    "MUSIC_NOT_FOUND",
                    "선택할 수 없는 배경음악입니다.",
                    field="music_track_id",
                )
            exhibition.music_track = track
    return _save(db, exhibition)


def update_settings(db: Session, exhibition: Exhibition, data: SettingsRequest) -> Exhibition:
    for name in data.model_fields_set:
        setattr(exhibition, name, getattr(data, name))
    return _save(db, exhibition)


def _new_slug(db: Session) -> str:
    while True:
        slug = secrets.token_urlsafe(6)
        if not repository.slug_exists(db, slug):
            return slug


def publish(db: Session, exhibition: Exhibition) -> Exhibition:
    _ensure_publishable(db, exhibition)
    if exhibition.status != "published":
        exhibition.status = "published"
        exhibition.published_at = datetime.now(UTC)
        exhibition.share_slug = exhibition.share_slug or _new_slug(db)
        db.commit()
    return exhibition


def delete(db: Session, exhibition: Exhibition) -> None:
    db.delete(exhibition)
    db.commit()
