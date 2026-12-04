from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class ExhibitionLike(Base):
    __tablename__ = "exhibition_likes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    exhibition_id: Mapped[int] = mapped_column(
        ForeignKey("exhibitions.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)


class ArtworkLike(Base):
    __tablename__ = "artwork_likes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    artwork_id: Mapped[int] = mapped_column(
        ForeignKey("artworks.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)


class ExhibitionView(Base):
    """조회수를 중복으로 세지 않으려고 '누가 언제 마지막으로 봤는지'를 기록한다.

    viewer_key: 로그인한 사람은 "user:{id}", 아닌 사람은 IP와 브라우저 정보를 해시한 값.
    IP를 그대로 저장하지 않는다.
    """

    __tablename__ = "exhibition_views"

    exhibition_id: Mapped[int] = mapped_column(
        ForeignKey("exhibitions.id", ondelete="CASCADE"), primary_key=True
    )
    viewer_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    viewed_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)


class ExhibitionPresence(Base):
    """지금 관람 중인 사람 (10-1 "지금 12명 관람 중"). 관람 화면이 30초마다 신호를 보낸다.

    viewer_key는 조회수와 같은 방식 (로그인한 사람은 user id, 아니면 IP·브라우저 해시).
    """

    __tablename__ = "exhibition_presence"

    exhibition_id: Mapped[int] = mapped_column(
        ForeignKey("exhibitions.id", ondelete="CASCADE"), primary_key=True
    )
    viewer_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    last_seen_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now, index=True)
