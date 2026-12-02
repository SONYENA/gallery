from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login import service
from login.schemas import LoginRequest, RefreshRequest, TokenResponse

router = APIRouter(tags=["로그인"])

DbSession = Annotated[Session, Depends(get_db)]
INVALID_INPUT = {422: {"model": ErrorResponse, "description": "입력값 오류"}}


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="로그인",
    description="아이디 또는 이메일로 로그인하고 access_token과 refresh_token을 발급받습니다.",
    responses={
        401: {"model": ErrorResponse, "description": "로그인 정보 불일치"},
        **INVALID_INPUT,
    },
)
def login(data: LoginRequest, db: DbSession) -> TokenResponse:
    return service.login(db, data)


@router.post(
    "/login/refresh",
    response_model=TokenResponse,
    summary="로그인 유지 (토큰 재발급)",
    description=(
        "access_token이 만료되면 refresh_token을 보내 새 토큰을 받습니다. "
        "보낸 refresh_token은 더 쓸 수 없으니 응답의 새 refresh_token으로 바꿔 저장하세요. "
        "**이미 쓴 refresh_token을 다시 보내면 유출로 판단해 모든 기기에서 로그아웃됩니다.** "
        "여러 요청이 동시에 만료되어도 재발급은 한 번만 요청하세요."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "만료·사용됨·없는 토큰 (다시 로그인 필요)"},
        **INVALID_INPUT,
    },
)
def refresh(data: RefreshRequest, db: DbSession) -> TokenResponse:
    return service.refresh(db, data.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="로그아웃",
    description=(
        "refresh_token을 무효화합니다. 이미 무효인 토큰이어도 성공으로 응답합니다. "
        "앱에 저장된 두 토큰도 지워 주세요."
    ),
    responses=INVALID_INPUT,
)
def logout(data: RefreshRequest, db: DbSession) -> None:
    service.logout(db, data.refresh_token)
