from datetime import UTC, datetime

from fastapi import status
from sqlalchemy.orm import Session

from artworks.models import Artwork
from core.exceptions import AppError
from exhibitions.models import Exhibition
from exhibitions.schemas import OwnerResponse
from notifications import repository
from notifications.models import Notification
from notifications.schemas import (
    NotificationArtwork,
    NotificationExhibition,
    NotificationListResponse,
    NotificationResponse,
)
from notifications.types import CATEGORY_BY_TYPE, TYPES_BY_CATEGORY
from users.models import User

PREVIEW_LENGTH = 30
GROUPED_TYPES = {"exhibition_like", "artwork_like"}


def _preview(content: str) -> str:
    line = " ".join(content.split())
    return line if len(line) <= PREVIEW_LENGTH else line[:PREVIEW_LENGTH] + "…"


def _notify(
    db: Session,
    recipient_id: int,
    type: str,
    actor_id: int,
    *,
    exhibition_id: int | None = None,
    artwork_id: int | None = None,
    preview: str | None = None,
) -> None:
    """알림을 하나 남긴다. 내가 한 일은 나에게 알리지 않는다."""
    if actor_id == recipient_id:
        return
    now = datetime.now(UTC)
    if type in GROUPED_TYPES:
        target = {"exhibition_id": exhibition_id} if type == "exhibition_like" else {"artwork_id": artwork_id}
        existing = repository.find_unread(db, recipient_id, type, **target)
        if existing is not None:
            repository.bump(existing, actor_id, now)
            db.commit()
            return
    if type == "follow":
        # 이웃 추가·취소를 반복해도 알림이 쌓이지 않게 한다.
        existing = repository.find_unread(db, recipient_id, type, actor_id=actor_id)
        if existing is not None:
            existing.created_at = now
            db.commit()
            return
    db.add(
        Notification(
            recipient_id=recipient_id,
            type=type,
            actor_id=actor_id,
            exhibition_id=exhibition_id,
            artwork_id=artwork_id,
            preview=preview,
            created_at=now,
        )
    )
    db.commit()


# ---------- 다른 앱에서 부르는 함수 ----------


def on_follow(db: Session, follower: User, followee: User) -> None:
    _notify(db, followee.id, "follow", follower.id)


def on_exhibition_like(db: Session, user: User, exhibition: Exhibition) -> None:
    _notify(db, exhibition.owner_id, "exhibition_like", user.id, exhibition_id=exhibition.id)


def on_artwork_like(db: Session, user: User, artwork: Artwork, exhibition: Exhibition) -> None:
    _notify(db, exhibition.owner_id, "artwork_like", user.id, exhibition_id=exhibition.id, artwork_id=artwork.id)


def on_guestbook(db: Session, user: User, exhibition: Exhibition, content: str) -> None:
    _notify(db, exhibition.owner_id, "guestbook", user.id, exhibition_id=exhibition.id, preview=_preview(content))


def on_comment(
    db: Session, user: User, artwork: Artwork, exhibition: Exhibition, content: str, parent_author_id: int | None
) -> None:
    """댓글은 작가에게, 답글은 원래 댓글을 쓴 사람에게 알린다."""
    if parent_author_id is None:
        recipient, type = exhibition.owner_id, "artwork_comment"
    else:
        recipient, type = parent_author_id, "comment_reply"
    _notify(
        db, recipient, type, user.id, exhibition_id=exhibition.id, artwork_id=artwork.id, preview=_preview(content)
    )


def on_exhibition_event(db: Session, exhibition: Exhibition, type: str, recipient_ids: set[int]) -> None:
    """전시 오픈, 오픈 D-1. 작가가 보낸 알림으로 표시한다."""
    now = datetime.now(UTC)
    db.add_all(
        Notification(
            recipient_id=recipient_id,
            type=type,
            actor_id=exhibition.owner_id,
            exhibition_id=exhibition.id,
            created_at=now,
        )
        for recipient_id in recipient_ids - {exhibition.owner_id}
    )
    db.commit()


# ---------- 문구 ----------


def _subject_particle(word: str) -> str:
    """'빛이', '여름이' / '바다가'처럼 받침에 따라 이/가를 붙인다."""
    last = word[-1] if word else ""
    if "가" <= last <= "힣":
        return "이" if (ord(last) - ord("가")) % 28 else "가"
    return "이(가)"


def _message(n: Notification) -> str:
    name = n.actor.nickname if n.actor else "알 수 없음"
    who = f"{name}님" if n.actor_count <= 1 else f"{name}님 외 {n.actor_count - 1}명"
    title = (n.exhibition.title if n.exhibition else None) or "제목 없는 전시"
    match n.type:
        case "exhibition_opened":
            return f"{name}님의 전시 {title}{_subject_particle(title)} 오픈했어요"
        case "exhibition_opening_soon":
            return f"{name}님의 전시 오픈이 D-1 남았어요"
        case "exhibition_like":
            return f"{who}이 내 전시를 좋아해요"
        case "artwork_like":
            return f"{who}이 작품을 좋아해요"
        case "guestbook":
            return f'{name}님이 방명록을 남겼어요 "{n.preview}"'
        case "artwork_comment":
            return f'{name}님이 작품에 댓글을 남겼어요 "{n.preview}"'
        case "comment_reply":
            return f'{name}님이 내 댓글에 답글을 남겼어요 "{n.preview}"'
        case "follow":
            return f"{name}님이 나를 이웃으로 추가했어요"
    return ""


def to_response(n: Notification) -> NotificationResponse:
    return NotificationResponse(
        id=n.id,
        type=n.type,
        category=CATEGORY_BY_TYPE[n.type],
        message=_message(n),
        actor=OwnerResponse.model_validate(n.actor) if n.actor else None,
        others_count=max(n.actor_count - 1, 0),
        exhibition=NotificationExhibition(
            id=n.exhibition.id,
            title=n.exhibition.title,
            cover_image_url=n.exhibition.cover_image.url if n.exhibition.cover_image else None,
        )
        if n.exhibition
        else None,
        artwork=NotificationArtwork(id=n.artwork.id, title=n.artwork.title, image_url=n.artwork.image.url)
        if n.artwork
        else None,
        preview=n.preview,
        is_read=n.is_read,
        created_at=n.created_at,
    )


# ---------- 조회·읽음 ----------


def list_mine(db: Session, user: User, category: str | None, limit: int, offset: int) -> NotificationListResponse:
    types = TYPES_BY_CATEGORY[category] if category else None
    total, items = repository.list_for(db, user.id, types, limit, offset)
    return NotificationListResponse(
        unread_count=repository.count_unread(db, user.id),
        total=total,
        items=[to_response(n) for n in items],
    )


def unread_count(db: Session, user: User) -> int:
    return repository.count_unread(db, user.id)


def read_all(db: Session, user: User, category: str | None) -> None:
    repository.mark_read(db, user.id, TYPES_BY_CATEGORY[category] if category else None)
    db.commit()


def read_one(db: Session, user: User, notification_id: int) -> None:
    notification = db.get(Notification, notification_id)
    if notification is None or notification.recipient_id != user.id:
        raise AppError(status.HTTP_404_NOT_FOUND, "NOTIFICATION_NOT_FOUND", "알림을 찾을 수 없습니다.")
    notification.is_read = True
    db.commit()
