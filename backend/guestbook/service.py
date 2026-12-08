from datetime import UTC, datetime
from typing import Literal

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from exhibitions import repository as exhibition_repository
from exhibitions import service as exhibitions
from exhibitions.models import Exhibition
from exhibitions.schemas import OwnerResponse
from guestbook import repository
from guestbook.models import GuestbookEntry
from guestbook.schemas import (
    GuestbookCreateRequest,
    GuestbookEntryResponse,
    GuestbookListResponse,
    GuestbookUpdateRequest,
)
from likes.schemas import LikeResponse
from notifications import service as notifications
from users.models import User


def _not_found() -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, "GUESTBOOK_ENTRY_NOT_FOUND", "방명록 글을 찾을 수 없습니다.")


def _is_owner(exhibition: Exhibition, user: User | None) -> bool:
    return user is not None and user.id == exhibition.owner_id


def is_visible(exhibition: Exhibition, viewer: User | None) -> bool:
    """'방명록 허용'을 끄면 작가 본인만 기존 글을 볼 수 있다."""
    return exhibition.allow_guestbook or _is_owner(exhibition, viewer)


def to_responses(
    db: Session, entries: list[GuestbookEntry], exhibition: Exhibition, viewer: User | None
) -> list[GuestbookEntryResponse]:
    ids = [e.id for e in entries]
    counts = repository.like_counts(db, ids)
    liked = repository.liked_ids(db, viewer.id, ids) if viewer is not None else set()
    return [
        GuestbookEntryResponse(
            id=e.id,
            exhibition_id=e.exhibition_id,
            author=OwnerResponse.model_validate(e.author),
            content=e.content,
            like_count=exhibitions.visible_like_count(exhibition, viewer, counts.get(e.id, 0)),
            is_liked=e.id in liked,
            can_delete=viewer is not None and (viewer.id == e.author_id or _is_owner(exhibition, viewer)),
            can_edit=viewer is not None and viewer.id == e.author_id,
            created_at=e.created_at,
            edited_at=e.edited_at,
        )
        for e in entries
    ]


# ---------- 목록·작성·삭제 ----------


def list_entries(
    db: Session,
    exhibition_id: int,
    viewer: User | None,
    sort: Literal["latest", "likes"],
    limit: int,
    offset: int,
    share_slug: str | None,
) -> GuestbookListResponse:
    exhibition = exhibitions.get_viewable(db, exhibition_id, viewer, share_slug)
    if not is_visible(exhibition, viewer):
        return GuestbookListResponse(total=0, items=[])
    entries = repository.list_by_exhibition(db, exhibition.id, sort, limit, offset)
    return GuestbookListResponse(
        total=repository.count_by_exhibition(db, exhibition.id),
        items=to_responses(db, entries, exhibition, viewer),
    )


def create(
    db: Session, user: User, exhibition_id: int, data: GuestbookCreateRequest, share_slug: str | None
) -> GuestbookEntryResponse:
    exhibition = exhibitions.get_viewable(db, exhibition_id, user, share_slug)
    if exhibition.status != "published":
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "NOT_PUBLISHED", "발행한 전시회에만 방명록을 남길 수 있습니다."
        )
    if not exhibition.allow_guestbook:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "GUESTBOOK_DISABLED", "이 전시회는 방명록을 받지 않습니다."
        )
    entry = GuestbookEntry(exhibition_id=exhibition.id, author=user, content=data.content)
    db.add(entry)
    db.commit()
    notifications.on_guestbook(db, user, exhibition, data.content)
    return to_responses(db, [entry], exhibition, user)[0]


def update(db: Session, user: User, entry_id: int, data: GuestbookUpdateRequest) -> GuestbookEntryResponse:
    """내가 쓴 글만 고칠 수 있다. 전시 작가도 남의 글은 못 고친다."""
    entry = repository.get(db, entry_id)
    if entry is None or entry.author_id != user.id:
        raise _not_found()
    exhibition = exhibition_repository.get(db, entry.exhibition_id)
    entry.content = data.content
    entry.edited_at = datetime.now(UTC)
    db.commit()
    return to_responses(db, [entry], exhibition, user)[0]


def delete(db: Session, user: User, entry_id: int) -> None:
    """글쓴이와 전시 작가가 지울 수 있다. 전시를 더 이상 볼 수 없어도 내 글은 지울 수 있다."""
    entry = repository.get(db, entry_id)
    if entry is None:
        raise _not_found()
    exhibition = exhibition_repository.get(db, entry.exhibition_id)
    if user.id != entry.author_id and not _is_owner(exhibition, user):
        raise _not_found()
    db.delete(entry)
    db.commit()


# ---------- 좋아요 ----------


def _get_viewable(
    db: Session, entry_id: int, viewer: User, share_slug: str | None
) -> tuple[GuestbookEntry, Exhibition]:
    entry = repository.get(db, entry_id)
    if entry is None:
        raise _not_found()
    try:
        exhibition = exhibitions.get_viewable(db, entry.exhibition_id, viewer, share_slug)
    except AppError:
        raise _not_found() from None
    if not is_visible(exhibition, viewer):
        raise _not_found()
    return entry, exhibition


def _like_result(db: Session, user: User, entry: GuestbookEntry, exhibition: Exhibition) -> LikeResponse:
    count = repository.like_counts(db, [entry.id]).get(entry.id, 0)
    return LikeResponse(
        is_liked=repository.is_liked(db, user.id, entry.id),
        like_count=exhibitions.visible_like_count(exhibition, user, count),
    )


def like(db: Session, user: User, entry_id: int, share_slug: str | None) -> LikeResponse:
    entry, exhibition = _get_viewable(db, entry_id, user, share_slug)
    if not repository.is_liked(db, user.id, entry.id):
        repository.add_like(db, user.id, entry.id)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return _like_result(db, user, entry, exhibition)


def unlike(db: Session, user: User, entry_id: int, share_slug: str | None) -> LikeResponse:
    entry, exhibition = _get_viewable(db, entry_id, user, share_slug)
    repository.remove_like(db, user.id, entry.id)
    db.commit()
    return _like_result(db, user, entry, exhibition)
