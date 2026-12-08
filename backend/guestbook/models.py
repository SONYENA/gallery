from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from users.models import User

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class GuestbookEntry(Base):
    """전시회 방명록 글 (화면 12)."""

    __tablename__ = "guestbook_entries"
    __table_args__ = (Index("ix_guestbook_entries_exhibition_created", "exhibition_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exhibition_id: Mapped[int] = mapped_column(ForeignKey("exhibitions.id", ondelete="CASCADE"))
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    content: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
    edited_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)

    author: Mapped[User] = relationship(lazy="joined")


class GuestbookLike(Base):
    __tablename__ = "guestbook_likes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("guestbook_entries.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
