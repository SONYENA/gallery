from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from users import service
from users.models import User
from users.schemas import ProfileResponse, UpdateMeRequest, UserResponse

router = APIRouter(prefix="/users", tags=["사용자"])

DbSession = Annotated[Session, Depends(get_db)]
UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="내 정보 조회",
    description="로그인 토큰이 필요합니다. 우측 상단 **Authorize**에 `access_token`을 넣고 호출하세요.",
    responses=UNAUTHORIZED,
)
def read_me(user: CurrentUser) -> User:
    return user


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="프로필 수정",
    description=(
        "보낸 항목만 바뀝니다. 한 줄 소개를 지우려면 `\"bio\": \"\"`, "
        "프로필 사진을 지우려면 `\"profile_image_id\": null`을 보내세요."
    ),
    responses={
        **UNAUTHORIZED,
        422: {"model": ErrorResponse, "description": "입력값 오류"},
    },
)
def update_me(data: UpdateMeRequest, user: CurrentUser, db: DbSession) -> User:
    return service.update_me(db, user, data)


@router.get(
    "/{user_id}",
    response_model=ProfileResponse,
    summary="작가 프로필 조회",
    responses={404: {"model": ErrorResponse, "description": "없는 사용자"}},
)
def read_profile(user_id: int, db: DbSession) -> User:
    return service.get_profile(db, user_id)
