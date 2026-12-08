from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship

from artworks.models import Artwork
from core.database import Base

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class ExhibitionBlock(Base):
    """전시 구성 (D4). 작품·글·구분선을 관람 순서대로 놓는다.

    - artwork: 작품 하나를 가리킨다. 작품마다 블록이 정확히 하나 있다.
    - text: 작가 코멘트·소개 문장. 내용은 마크다운 (굵게, 기울임, 링크).
    - divider: 장면을 나누는 선 또는 여백.
    """

    __tablename__ = "exhibition_blocks"
    __table_args__ = (Index("ix_exhibition_blocks_exhibition_position", "exhibition_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exhibition_id: Mapped[int] = mapped_column(ForeignKey("exhibitions.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String(10))

    # type == "artwork"
    artwork_id: Mapped[int | None] = mapped_column(
        ForeignKey("artworks.id", ondelete="CASCADE"), unique=True
    )
    # type == "text"
    text_style: Mapped[str | None] = mapped_column(String(10))
    content: Mapped[str | None] = mapped_column(String(500))
    align: Mapped[str | None] = mapped_column(String(10))
    # type == "divider"
    divider_style: Mapped[str | None] = mapped_column(String(10))

    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)

    artwork: Mapped[Artwork | None] = relationship(lazy="joined")
