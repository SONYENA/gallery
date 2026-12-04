from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, Double, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from music.models import MusicTrack
from uploads.models import Image
from users.models import User

UtcDateTime = DateTime().with_variant(DATETIME(fsp=6), "mysql")


def _now() -> datetime:
    return datetime.now(UTC)


class Exhibition(Base):
    __tablename__ = "exhibitions"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default="draft")

    # 기본 정보 (C2). 임시저장 단계에서는 모두 비어 있을 수 있다.
    title: Mapped[str | None] = mapped_column(String(60))
    subtitle: Mapped[str | None] = mapped_column(String(100))
    category: Mapped[str | None] = mapped_column(String(20), index=True)
    cover_image_id: Mapped[int | None] = mapped_column(
        ForeignKey("images.id", ondelete="SET NULL")
    )
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)

    # 장소 (C2-2). 카카오 검색 결과에서 고른 값을 그대로 복사해 둔다.
    place_kakao_id: Mapped[str | None] = mapped_column(String(30))
    place_name: Mapped[str | None] = mapped_column(String(100))
    place_road_address: Mapped[str | None] = mapped_column(String(200))
    place_address: Mapped[str | None] = mapped_column(String(200))
    # MySQL FLOAT는 정밀도가 7자리뿐이라 좌표가 어긋나므로 DOUBLE을 쓴다.
    place_lat: Mapped[float | None] = mapped_column(Double)
    place_lng: Mapped[float | None] = mapped_column(Double)
    place_map_url: Mapped[str | None] = mapped_column(String(255))

    # 전시관 꾸미기 (C3, C4)
    theme: Mapped[str | None] = mapped_column(String(20))
    layout: Mapped[str | None] = mapped_column(String(20))
    background_color: Mapped[str | None] = mapped_column(String(7))
    accent_color: Mapped[str | None] = mapped_column(String(7))
    font: Mapped[str | None] = mapped_column(String(20))
    cover_style: Mapped[str | None] = mapped_column(String(20))
    music_track_id: Mapped[int | None] = mapped_column(
        ForeignKey("music_tracks.id", ondelete="SET NULL")
    )
    music_autoplay: Mapped[bool] = mapped_column(Boolean, default=True)

    # 공개 설정 (D6). 기본값은 디자인 화면에 켜져 있는 상태를 따른다.
    visibility: Mapped[str] = mapped_column(String(20), default="public")
    allow_guestbook: Mapped[bool] = mapped_column(Boolean, default=True)
    show_like_count: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_artwork_comments: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    allow_save_share: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_close_after_end: Mapped[bool] = mapped_column(Boolean, default=True)

    # 발행 (D7). 공유 링크는 처음 발행할 때 만든다.
    share_slug: Mapped[str | None] = mapped_column(String(20), unique=True)

    # 오픈 예약 (E3, E4). status가 scheduled일 때 opens_at에 자동으로 발행된다.
    opens_at: Mapped[datetime | None] = mapped_column(UtcDateTime, index=True)
    notify_followers_on_open: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    show_poster_before_open: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    show_live_viewers: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    # "오픈 D-1" 알림을 보낸 시각 (한 번만 보내려고)
    open_reminder_sent_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    # 조회수. 같은 사람이 30분 안에 다시 보면 세지 않는다 (likes.service.record_view).
    view_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    published_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now, onupdate=_now)

    owner: Mapped[User] = relationship(lazy="joined")
    cover_image: Mapped[Image | None] = relationship(lazy="joined")
    music_track: Mapped[MusicTrack | None] = relationship(lazy="joined")


class OpenAlert(Base):
    """오픈 예정 전시의 "오픈 알림 받기" (E3)."""

    __tablename__ = "exhibition_open_alerts"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    exhibition_id: Mapped[int] = mapped_column(
        ForeignKey("exhibitions.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=_now)
