from typing import Annotated

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import AppError
from core.security import decode_access_token
from users import repository
from users.models import User

bearer = HTTPBearer(
    auto_error=False, description="로그인 응답의 access_token을 입력하세요."
)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user_id = decode_access_token(credentials.credentials) if credentials else None
    user = repository.get_by_id(db, user_id) if user_id is not None else None
    if user is None:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHORIZED",
            "로그인이 필요합니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User | None:
    """로그인하지 않아도 되는 API용. 토큰이 없으면 None.

    토큰을 보냈는데 만료·위조되었으면 401을 돌려준다. 그래야 앱이 토큰을 재발급받는다.
    (그냥 비로그인으로 처리하면 이웃 공개 전시가 "없음"으로 보이는 문제가 생긴다.)
    """
    if credentials is None:
        return None
    return get_current_user(credentials, db)


OptionalUser = Annotated[User | None, Depends(get_optional_user)]
