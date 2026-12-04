import hashlib
from datetime import UTC, datetime, timedelta

from fastapi import Request, status
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from artworks import service as artworks
from core.config import get_settings
from core.exceptions import AppError
from exhibitions import service as exhibitions
from exhibitions.models import Exhibition
from likes import repository
from likes.schemas import LikeResponse
from notifications import service as notifications
from users.models import User

# 같은 사람이 이 시간 안에 다시 보면 조회수를 올리지 않는다.
VIEW_WINDOW = timedelta(minutes=30)


def _ensure_published(exhibition: Exhibition) -> None:
    if exhibition.status != "published":
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "NOT_PUBLISHED",
            "발행한 전시회에만 좋아요를 누를 수 있습니다.",
        )


def _commit_ignoring_duplicate(db: Session) -> bool:
    """새로 저장했으면 True."""
    try:
        db.commit()
    except IntegrityError:
        # 같은 요청이 동시에 들어와 이미 저장된 경우. 결과는 같으므로 성공으로 본다.
        db.rollback()
        return False
    return True


# ---------- 전시회 ----------


def _exhibition_result(db: Session, user: User, exhibition: Exhibition) -> LikeResponse:
    count = repository.exhibition_like_counts(db, [exhibition.id]).get(exhibition.id, 0)
    return LikeResponse(
        is_liked=repository.exhibition_liked(db, user.id, exhibition.id),
        like_count=exhibitions.visible_like_count(exhibition, user, count),
    )


def like_exhibition(
    db: Session, user: User, exhibition_id: int, share_slug: str | None = None
) -> LikeResponse:
    exhibition = exhibitions.get_viewable(db, exhibition_id, user, share_slug)
    _ensure_published(exhibition)
    if not repository.exhibition_liked(db, user.id, exhibition.id):
        repository.add_exhibition_like(db, user.id, exhibition.id)
        if _commit_ignoring_duplicate(db):
            notifications.on_exhibition_like(db, user, exhibition)
    return _exhibition_result(db, user, exhibition)


def unlike_exhibition(
    db: Session, user: User, exhibition_id: int, share_slug: str | None = None
) -> LikeResponse:
    exhibition = exhibitions.get_viewable(db, exhibition_id, user, share_slug)
    repository.remove_exhibition_like(db, user.id, exhibition.id)
    db.commit()
    return _exhibition_result(db, user, exhibition)


# ---------- 작품 ----------


def _artwork_result(db: Session, user: User, artwork_id: int, exhibition: Exhibition) -> LikeResponse:
    count = repository.artwork_like_counts(db, [artwork_id]).get(artwork_id, 0)
    return LikeResponse(
        is_liked=repository.artwork_liked(db, user.id, artwork_id),
        like_count=exhibitions.visible_like_count(exhibition, user, count),
    )


def like_artwork(
    db: Session, user: User, artwork_id: int, share_slug: str | None = None
) -> LikeResponse:
    artwork = artworks.get_viewable(db, artwork_id, user, share_slug)
    exhibition = exhibitions.get_viewable(db, artwork.exhibition_id, user, share_slug)
    _ensure_published(exhibition)
    if not repository.artwork_liked(db, user.id, artwork.id):
        repository.add_artwork_like(db, user.id, artwork.id)
        if _commit_ignoring_duplicate(db):
            notifications.on_artwork_like(db, user, artwork, exhibition)
    return _artwork_result(db, user, artwork_id, exhibition)


def unlike_artwork(
    db: Session, user: User, artwork_id: int, share_slug: str | None = None
) -> LikeResponse:
    artwork = artworks.get_viewable(db, artwork_id, user, share_slug)
    exhibition = exhibitions.get_viewable(db, artwork.exhibition_id, user, share_slug)
    repository.remove_artwork_like(db, user.id, artwork.id)
    db.commit()
    return _artwork_result(db, user, artwork_id, exhibition)


# ---------- 조회수 ----------


def _viewer_key(request: Request, viewer: User | None) -> str:
    # IP를 그대로 저장하지 않도록 서버 비밀값을 섞어 해시한다.
    if viewer is not None:
        raw = f"user:{viewer.id}"
    else:
        ip = request.client.host if request.client else ""
        raw = f"anon:{ip}:{request.headers.get('user-agent', '')}"
    secret = get_settings().jwt_secret_key
    return hashlib.sha256(f"{secret}:{raw}".encode()).hexdigest()


def record_view(db: Session, exhibition: Exhibition, viewer: User | None, request: Request) -> None:
    """관람 화면을 열 때 조회수를 올린다. 작가 본인과 임시저장 전시는 세지 않는다.

    잠금 읽기(SELECT ... FOR UPDATE)를 쓰면 MySQL에서 동시에 처음 볼 때 교착 상태가 생기므로,
    먼저 새로 넣어 보고 이미 있으면 '30분이 지났을 때만' 시각을 바꾼다.
    조회수 때문에 관람 화면이 실패하면 안 되므로 DB 잠금 오류는 세지 않고 넘어간다.
    """
    if exhibition.status != "published":
        return
    if viewer is not None and viewer.id == exhibition.owner_id:
        return
    key = _viewer_key(request, viewer)
    now = datetime.now(UTC)
    try:
        try:
            repository.add_view(db, exhibition.id, key, now)
            db.flush()
        except IntegrityError:
            # 전에 본 적이 있다.
            db.rollback()
            if not repository.refresh_view_if_older(db, exhibition.id, key, now, now - VIEW_WINDOW):
                db.rollback()
                return
        repository.increase_view_count(db, exhibition.id)
        db.commit()
    except (IntegrityError, OperationalError):
        db.rollback()
    finally:
        db.expire(exhibition, ["view_count"])
