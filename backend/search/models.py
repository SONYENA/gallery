from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class SearchHistory(Base):
    """최근 검색어 (06). 같은 검색어는 한 줄로, 마지막으로 검색한 시각만 바꾼다.

    여러 사람이 최근에 검색한 말은 "추천 검색어"에도 쓴다.
    """

    __tablename__ = "search_history"
    __table_args__ = (
        UniqueConstraint("user_id", "query"),
        Index("ix_search_history_searched_at", "searched_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    query: Mapped[str] = mapped_column(String(50))
    searched_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
