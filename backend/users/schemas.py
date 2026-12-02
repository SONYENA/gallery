from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict


def _ensure_utc(value: datetime) -> datetime:
    # DB는 시간대 정보를 저장하지 않으므로 UTC로 복원한다.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None
    created_at: Annotated[datetime, AfterValidator(_ensure_utc)]
