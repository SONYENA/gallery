from fastapi import status
from sqlalchemy.orm import Session

from core.exceptions import AppError
from core.security import create_access_token, verify_password
from login.schemas import LoginRequest, TokenResponse
from users import repository


def login(db: Session, data: LoginRequest) -> TokenResponse:
    if "@" in data.identifier:
        user = repository.get_by_email(db, data.identifier)
    else:
        user = repository.get_by_username(db, data.identifier)

    if not verify_password(data.password, user.password_hash if user else None):
        # 가입 여부가 드러나지 않도록 실패 사유를 구분하지 않는다.
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_CREDENTIALS",
            "아이디(이메일) 또는 비밀번호가 올바르지 않습니다.",
        )

    token, expires_in = create_access_token(user.id)
    return TokenResponse(access_token=token, expires_in=expires_in)
