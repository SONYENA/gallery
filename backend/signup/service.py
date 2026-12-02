from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from core.security import hash_password
from signup.schemas import SignupRequest
from users import repository
from users.models import User


def _username_taken() -> AppError:
    return AppError(
        status.HTTP_409_CONFLICT,
        "USERNAME_TAKEN",
        "이미 사용 중인 아이디입니다.",
        field="username",
    )


def signup(db: Session, data: SignupRequest) -> User:
    if repository.get_by_username(db, data.username):
        raise _username_taken()
    try:
        return repository.create(db, data.username, hash_password(data.password))
    except IntegrityError as exc:
        # 같은 아이디로 동시에 가입 요청이 들어온 경우
        db.rollback()
        raise _username_taken() from exc
