from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from signup import service
from signup.schemas import SignupRequest
from users.models import User
from users.schemas import UserResponse

router = APIRouter(prefix="/signup", tags=["회원가입"])


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="회원가입",
    responses={
        409: {"model": ErrorResponse, "description": "아이디 중복"},
        422: {"model": ErrorResponse, "description": "입력값 오류"},
    },
)
def signup(data: SignupRequest, db: Annotated[Session, Depends(get_db)]) -> User:
    return service.signup(db, data)
