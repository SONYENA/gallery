from datetime import UTC, datetime

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, validates

from core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    # 회원가입 화면에서는 이메일을 받지 않으므로 비어 있을 수 있다.
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        # MySQL 기본 DATETIME은 초 단위로 반올림하므로 마이크로초까지 저장한다.
        DateTime().with_variant(DATETIME(fsp=6), "mysql"),
        default=lambda: datetime.now(UTC),
    )

    @validates("username", "email")
    def _lowercase(self, _key: str, value: str | None) -> str | None:
        return value.lower() if value is not None else None
