from typing import Literal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from comments.models import ArtworkComment, CommentLike


def get(db: Session, comment_id: int) -> ArtworkComment | None:
    return db.get(ArtworkComment, comment_id)


def count_by_artworks(db: Session, artwork_ids: list[int]) -> dict[int, int]:
    """작품별 댓글 수 (답글 포함, 삭제된 댓글 제외). "댓글 28"의 숫자."""
    if not artwork_ids:
        return {}
    rows = db.execute(
        select(ArtworkComment.artwork_id, func.count())
        .where(ArtworkComment.artwork_id.in_(artwork_ids), ArtworkComment.is_deleted.is_(False))
        .group_by(ArtworkComment.artwork_id)
    )
    return {artwork_id: count for artwork_id, count in rows}


def _top_level(artwork_id: int):
    return select(ArtworkComment).where(
        ArtworkComment.artwork_id == artwork_id, ArtworkComment.parent_id.is_(None)
    )


def count_top_level(db: Session, artwork_id: int) -> int:
    return db.scalar(select(func.count()).select_from(_top_level(artwork_id).subquery()))


def list_top_level(
    db: Session, artwork_id: int, sort: Literal["latest", "likes"], limit: int, offset: int
) -> list[ArtworkComment]:
    latest = (ArtworkComment.created_at.desc(), ArtworkComment.id.desc())
    query = _top_level(artwork_id)
    if sort == "likes":
        likes = (
            select(func.count())
            .where(CommentLike.comment_id == ArtworkComment.id)
            .correlate(ArtworkComment)
            .scalar_subquery()
        )
        query = query.order_by(likes.desc(), *latest)
    else:
        query = query.order_by(*latest)
    return list(db.scalars(query.limit(limit).offset(offset)))


def count_replies(db: Session, parent_ids: list[int]) -> dict[int, int]:
    if not parent_ids:
        return {}
    rows = db.execute(
        select(ArtworkComment.parent_id, func.count())
        .where(ArtworkComment.parent_id.in_(parent_ids))
        .group_by(ArtworkComment.parent_id)
    )
    return {parent_id: count for parent_id, count in rows}


def list_replies(db: Session, parent_id: int, limit: int, offset: int) -> list[ArtworkComment]:
    """답글은 대화 순서대로 (오래된 것부터)."""
    return list(
        db.scalars(
            select(ArtworkComment)
            .where(ArtworkComment.parent_id == parent_id)
            .order_by(ArtworkComment.created_at, ArtworkComment.id)
            .limit(limit)
            .offset(offset)
        )
    )


def like_counts(db: Session, comment_ids: list[int]) -> dict[int, int]:
    if not comment_ids:
        return {}
    rows = db.execute(
        select(CommentLike.comment_id, func.count())
        .where(CommentLike.comment_id.in_(comment_ids))
        .group_by(CommentLike.comment_id)
    )
    return {comment_id: count for comment_id, count in rows}


def liked_ids(db: Session, user_id: int, comment_ids: list[int]) -> set[int]:
    if not comment_ids:
        return set()
    return set(
        db.scalars(
            select(CommentLike.comment_id).where(
                CommentLike.user_id == user_id, CommentLike.comment_id.in_(comment_ids)
            )
        )
    )


def is_liked(db: Session, user_id: int, comment_id: int) -> bool:
    return db.get(CommentLike, (user_id, comment_id)) is not None


def add_like(db: Session, user_id: int, comment_id: int) -> None:
    db.add(CommentLike(user_id=user_id, comment_id=comment_id))


def remove_like(db: Session, user_id: int, comment_id: int) -> None:
    db.execute(delete(CommentLike).where(CommentLike.user_id == user_id, CommentLike.comment_id == comment_id))


def remove_all_likes(db: Session, comment_id: int) -> None:
    db.execute(delete(CommentLike).where(CommentLike.comment_id == comment_id))
