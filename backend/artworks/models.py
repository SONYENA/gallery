from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Double,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.mysql import DATETIME, VARCHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from uploads.models import Image

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


artwork_tags = Table(
    "artwork_tags",
    Base.metadata,
    Column("artwork_id", ForeignKey("artworks.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True),
    # 작가가 입력한 순서대로 보여준다.
    Column("position", Integer, nullable=False),
)


class Tag(Base):
    """작품 태그 (# 바다). 태그 검색에 쓰려고 이름별로 한 번만 저장한다."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    # MySQL 기본 비교는 악센트를 무시해 "café"와 "cafe"를 같은 값으로 본다. 글자 그대로 비교하게 한다.
    name: Mapped[str] = mapped_column(
        String(20).with_variant(VARCHAR(20, collation="utf8mb4_bin"), "mysql"), unique=True
    )


class Artwork(Base):
    """전시회에 속한 작품. 다른 전시회로 불러오면 복사본이 새로 만들어진다."""

    __tablename__ = "artworks"

    id: Mapped[int] = mapped_column(primary_key=True)
    exhibition_id: Mapped[int] = mapped_column(
        ForeignKey("exhibitions.id", ondelete="CASCADE"), index=True
    )
    # 전시회 안에서의 순서 (1부터). 관람 순서와 "01 바다의 오후"의 번호가 된다.
    position: Mapped[int] = mapped_column(Integer)
    # 복사본끼리 같은 사진 파일을 쓴다.
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id"), index=True)

    # 작품 정보 (D2)
    # 사진 여러 장을 한 번에 올리면 제목 없이 만들어지고, 작가가 나중에 채운다 (D1).
    title: Mapped[str | None] = mapped_column(String(60))
    description: Mapped[str | None] = mapped_column(Text)
    year: Mapped[int | None] = mapped_column(Integer)
    medium: Mapped[str | None] = mapped_column(String(50))
    width_cm: Mapped[float | None] = mapped_column(Double)
    height_cm: Mapped[float | None] = mapped_column(Double)

    # 작품 꾸미기 (D3)
    frame: Mapped[str] = mapped_column(String(10), default="none")
    mat: Mapped[str] = mapped_column(String(10), default="none")
    caption_position: Mapped[str] = mapped_column(String(10), default="bottom")
    display_size: Mapped[str] = mapped_column(String(10), default="medium")
    spotlight: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now, onupdate=_now)

    image: Mapped[Image] = relationship(lazy="joined")
    # 읽기 전용. 태그 저장은 순서를 함께 넣어야 해서 repository.set_tags로 한다.
    tags: Mapped[list[Tag]] = relationship(
        secondary=artwork_tags, lazy="selectin", order_by=artwork_tags.c.position, viewonly=True
    )
