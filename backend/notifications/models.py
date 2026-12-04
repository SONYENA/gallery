from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship

from artworks.models import Artwork
from core.database import Base
from exhibitions.models import Exhibition
from users.models import User

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class Notification(Base):
    """앱 안 알림 (화면 15). 문구는 응답을 만들 때 type과 연결된 데이터로 만든다."""

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_recipient_created", "recipient_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(30))
    # 알림을 만든 사람. 좋아요는 같은 대상끼리 묶어서 가장 최근 사람 + 나머지 수로 보여준다.
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    actor_count: Mapped[int] = mapped_column(Integer, default=1)
    exhibition_id: Mapped[int | None] = mapped_column(
        ForeignKey("exhibitions.id", ondelete="CASCADE"), index=True
    )
    artwork_id: Mapped[int | None] = mapped_column(ForeignKey("artworks.id", ondelete="CASCADE"), index=True)
    # 방명록·댓글 내용 앞부분 ("사진 너무 좋아요!")
    preview: Mapped[str | None] = mapped_column(String(60))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)

    actor: Mapped[User | None] = relationship(foreign_keys=[actor_id], lazy="joined")
    exhibition: Mapped[Exhibition | None] = relationship(lazy="joined")
    artwork: Mapped[Artwork | None] = relationship(lazy="joined")
