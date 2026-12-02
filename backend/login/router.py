from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login import service
from login.schemas import LoginRequest, TokenResponse

router = APIRouter(prefix="/login", tags=["로그인"])


@router.post(
    "",
    response_model=TokenResponse,
    summary="로그인",
    description="아이디 또는 이메일로 로그인하고 액세스 토큰을 발급받습니다.",
    responses={
        401: {"model": ErrorResponse, "description": "로그인 정보 불일치"},
        422: {"model": ErrorResponse, "description": "입력값 오류"},
    },
)
def login(data: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    return service.login(db, data)
