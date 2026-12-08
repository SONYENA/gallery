from datetime import UTC, datetime
from typing import Literal

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from artworks import service as artworks
from artworks.models import Artwork
from comments import repository
from comments.models import ArtworkComment
from comments.schemas import (
    CommentCreateRequest,
    CommentListResponse,
    CommentResponse,
    CommentUpdateRequest,
    ReplyListResponse,
)
from core.exceptions import AppError
from exhibitions import repository as exhibition_repository
from exhibitions import service as exhibitions
from exhibitions.models import Exhibition
from exhibitions.schemas import OwnerResponse
from likes.schemas import LikeResponse
from notifications import service as notifications
from users.models import User


def _not_found() -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, "COMMENT_NOT_FOUND", "댓글을 찾을 수 없습니다.")


def _is_owner(exhibition: Exhibition, user: User | None) -> bool:
    return user is not None and user.id == exhibition.owner_id


def is_visible(exhibition: Exhibition, viewer: User | None) -> bool:
    """'작품 댓글 허용'을 끄면 작가 본인만 기존 댓글을 볼 수 있다."""
    return exhibition.allow_artwork_comments or _is_owner(exhibition, viewer)


def _context(
    db: Session, artwork_id: int, viewer: User | None, share_slug: str | None
) -> tuple[Artwork, Exhibition]:
    artwork = artworks.get_viewable(db, artwork_id, viewer, share_slug)
    return artwork, exhibition_repository.get(db, artwork.exhibition_id)


def to_responses(
    db: Session, comments: list[ArtworkComment], exhibition: Exhibition, viewer: User | None
) -> list[CommentResponse]:
    ids = [c.id for c in comments]
    likes = repository.like_counts(db, ids)
    liked = repository.liked_ids(db, viewer.id, ids) if viewer is not None else set()
    replies = repository.count_replies(db, [c.id for c in comments if c.parent_id is None])
    responses = []
    for c in comments:
        mine = viewer is not None and viewer.id == c.author_id
        responses.append(
            CommentResponse(
                id=c.id,
                artwork_id=c.artwork_id,
                parent_id=c.parent_id,
                is_deleted=c.is_deleted,
                author=None if c.is_deleted else OwnerResponse.model_validate(c.author),
                is_artist=not c.is_deleted and c.author_id == exhibition.owner_id,
                content=None if c.is_deleted else c.content,
                like_count=exhibitions.visible_like_count(exhibition, viewer, likes.get(c.id, 0)),
                is_liked=c.id in liked,
                reply_count=replies.get(c.id, 0),
                can_edit=mine and not c.is_deleted,
                can_delete=not c.is_deleted and (mine or _is_owner(exhibition, viewer)),
                created_at=c.created_at,
                edited_at=c.edited_at,
            )
        )
    return responses


# ---------- 조회 ----------


def list_comments(
    db: Session,
    artwork_id: int,
    viewer: User | None,
    sort: Literal["latest", "likes"],
    limit: int,
    offset: int,
    share_slug: str | None,
) -> CommentListResponse:
    artwork, exhibition = _context(db, artwork_id, viewer, share_slug)
    if not is_visible(exhibition, viewer):
        return CommentListResponse(comment_count=0, total=0, items=[])
    comments = repository.list_top_level(db, artwork.id, sort, limit, offset)
    return CommentListResponse(
        comment_count=repository.count_by_artworks(db, [artwork.id]).get(artwork.id, 0),
        total=repository.count_top_level(db, artwork.id),
        items=to_responses(db, comments, exhibition, viewer),
    )


def _get_viewable(
    db: Session, comment_id: int, viewer: User | None, share_slug: str | None
) -> tuple[ArtworkComment, Exhibition]:
    comment = repository.get(db, comment_id)
    if comment is None:
        raise _not_found()
    try:
        _, exhibition = _context(db, comment.artwork_id, viewer, share_slug)
    except AppError:
        raise _not_found() from None
    if not is_visible(exhibition, viewer):
        raise _not_found()
    return comment, exhibition


def list_replies(
    db: Session, comment_id: int, viewer: User | None, limit: int, offset: int, share_slug: str | None
) -> ReplyListResponse:
    comment, exhibition = _get_viewable(db, comment_id, viewer, share_slug)
    if comment.parent_id is not None:
        raise _not_found()
    replies = repository.list_replies(db, comment.id, limit, offset)
    return ReplyListResponse(
        total=repository.count_replies(db, [comment.id]).get(comment.id, 0),
        items=to_responses(db, replies, exhibition, viewer),
    )


# ---------- 작성·수정·삭제 ----------


def create(
    db: Session, user: User, artwork_id: int, data: CommentCreateRequest, share_slug: str | None
) -> CommentResponse:
    artwork, exhibition = _context(db, artwork_id, user, share_slug)
    if exhibition.status != "published":
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "NOT_PUBLISHED", "발행한 전시회의 작품에만 댓글을 남길 수 있습니다."
        )
    if not exhibition.allow_artwork_comments:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "COMMENTS_DISABLED", "이 전시회는 작품 댓글을 받지 않습니다."
        )
    parent_id = parent_author_id = None
    if data.parent_id is not None:
        parent = repository.get(db, data.parent_id)
        if parent is None or parent.artwork_id != artwork.id or parent.is_deleted:
            raise AppError(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "COMMENT_NOT_FOUND",
                "답글을 달 댓글을 찾을 수 없습니다.",
                field="parent_id",
            )
        # 답글은 한 단계만: 답글에 답글을 달면 원래 댓글 아래로 붙인다.
        parent_id = parent.parent_id or parent.id
        parent_author_id = parent.author_id
    comment = ArtworkComment(artwork_id=artwork.id, author=user, parent_id=parent_id, content=data.content)
    db.add(comment)
    db.commit()
    notifications.on_comment(db, user, artwork, exhibition, data.content, parent_author_id)
    return to_responses(db, [comment], exhibition, user)[0]


def _get_existing(db: Session, comment_id: int) -> tuple[ArtworkComment, Exhibition]:
    comment = repository.get(db, comment_id)
    if comment is None or comment.is_deleted:
        raise _not_found()
    artwork = db.get(Artwork, comment.artwork_id)
    return comment, exhibition_repository.get(db, artwork.exhibition_id)


def update(db: Session, user: User, comment_id: int, data: CommentUpdateRequest) -> CommentResponse:
    comment, exhibition = _get_existing(db, comment_id)
    if comment.author_id != user.id:
        raise _not_found()
    comment.content = data.content
    comment.edited_at = datetime.now(UTC)
    db.commit()
    return to_responses(db, [comment], exhibition, user)[0]


def delete(db: Session, user: User, comment_id: int) -> None:
    """글쓴이와 전시 작가가 지울 수 있다."""
    comment, exhibition = _get_existing(db, comment_id)
    if comment.author_id != user.id and not _is_owner(exhibition, user):
        raise _not_found()

    if comment.parent_id is None and repository.count_replies(db, [comment.id]).get(comment.id, 0):
        # 답글이 남아 있으면 내용만 지우고 자리는 남긴다.
        comment.is_deleted = True
        repository.remove_all_likes(db, comment.id)
        db.commit()
        return

    parent_id = comment.parent_id
    db.delete(comment)
    db.flush()
    if parent_id is not None:
        parent = repository.get(db, parent_id)
        # 삭제된 댓글 아래 마지막 답글까지 지워지면 빈 자리도 정리한다.
        if parent is not None and parent.is_deleted and not repository.count_replies(db, [parent.id]):
            db.delete(parent)
    db.commit()


# ---------- 좋아요 ----------


def _like_target(
    db: Session, user: User, comment_id: int, share_slug: str | None
) -> tuple[ArtworkComment, Exhibition]:
    comment, exhibition = _get_viewable(db, comment_id, user, share_slug)
    if comment.is_deleted:
        raise _not_found()
    return comment, exhibition


def _like_result(db: Session, user: User, comment: ArtworkComment, exhibition: Exhibition) -> LikeResponse:
    count = repository.like_counts(db, [comment.id]).get(comment.id, 0)
    return LikeResponse(
        is_liked=repository.is_liked(db, user.id, comment.id),
        like_count=exhibitions.visible_like_count(exhibition, user, count),
    )


def like(db: Session, user: User, comment_id: int, share_slug: str | None) -> LikeResponse:
    comment, exhibition = _like_target(db, user, comment_id, share_slug)
    if not repository.is_liked(db, user.id, comment.id):
        repository.add_like(db, user.id, comment.id)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return _like_result(db, user, comment, exhibition)


def unlike(db: Session, user: User, comment_id: int, share_slug: str | None) -> LikeResponse:
    comment, exhibition = _like_target(db, user, comment_id, share_slug)
    repository.remove_like(db, user.id, comment.id)
    db.commit()
    return _like_result(db, user, comment, exhibition)
