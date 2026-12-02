from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from core.database import Base
from uploads.models import Image


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    # 다른 사람에게 보이는 이름. 가입할 때는 아이디로 채운다. 중복될 수 있다.
    nickname: Mapped[str] = mapped_column(String(20))
    bio: Mapped[str | None] = mapped_column(String(50))
    profile_image_id: Mapped[int | None] = mapped_column(
        ForeignKey("images.id", ondelete="SET NULL")
    )
    profile_image: Mapped[Image | None] = relationship(
        foreign_keys=[profile_image_id], lazy="joined"
    )
    # 회원가입 화면에서는 이메일을 받지 않으므로 비어 있을 수 있다.
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        # MySQL 기본 DATETIME은 초 단위로 반올림하므로 마이크로초까지 저장한다.
        DateTime().with_variant(DATETIME(fsp=6), "mysql"),
        default=lambda: datetime.now(UTC),
    )

    @property
    def profile_image_url(self) -> str | None:
        return self.profile_image.url if self.profile_image else None

    @validates("username", "email")
    def _lowercase(self, _key: str, value: str | None) -> str | None:
        return value.lower() if value is not None else None
