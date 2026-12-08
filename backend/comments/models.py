from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from users.models import User

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class ArtworkComment(Base):
    """작품 댓글 (10-5 ~ 10-7). 답글은 한 단계만: parent_id는 항상 최상위 댓글이다."""

    __tablename__ = "artwork_comments"
    __table_args__ = (
        Index("ix_artwork_comments_artwork_parent_created", "artwork_id", "parent_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    artwork_id: Mapped[int] = mapped_column(ForeignKey("artworks.id", ondelete="CASCADE"))
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("artwork_comments.id", ondelete="CASCADE"), index=True
    )
    content: Mapped[str] = mapped_column(String(300))
    # 답글이 달린 댓글을 지우면 대화 흐름이 끊기지 않게 "삭제된 댓글입니다"로 남긴다.
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
    edited_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    author: Mapped[User] = relationship(lazy="joined")


class CommentLike(Base):
    __tablename__ = "comment_likes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    comment_id: Mapped[int] = mapped_column(
        ForeignKey("artwork_comments.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
