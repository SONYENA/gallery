from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base
from core.storage import get_storage


class MusicTrack(Base):
    """전시 배경음악. catalog.json에 적은 Jamendo 곡을 `python -m music.sync`로 채운다."""

    __tablename__ = "music_tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    jamendo_id: Mapped[str] = mapped_column(String(20), unique=True)
    genre: Mapped[str] = mapped_column(String(20), index=True)
    sort_order: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    artist: Mapped[str] = mapped_column(String(200))
    duration_seconds: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(255))
    # CC 라이선스는 곡이 재생되는 곳에 저작자 표시를 해야 하므로 함께 저장한다.
    license_name: Mapped[str] = mapped_column(String(50))
    license_url: Mapped[str] = mapped_column(String(255))
    source_url: Mapped[str] = mapped_column(String(255))
    # 곡을 지우지 않고 내린다. 이미 이 곡을 쓰는 전시회가 있을 수 있기 때문이다.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime().with_variant(DATETIME(fsp=6), "mysql"),
        default=lambda: datetime.now(UTC),
    )

    @property
    def audio_url(self) -> str:
        return get_storage().url(self.storage_key)
