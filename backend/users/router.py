from fastapi import APIRouter

from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from users.models import User
from users.schemas import UserResponse

router = APIRouter(prefix="/users", tags=["사용자"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="내 정보 조회",
    description="로그인 토큰이 필요합니다. 우측 상단 **Authorize**에 `access_token`을 넣고 호출하세요.",
    responses={401: {"model": ErrorResponse, "description": "인증 실패"}},
)
def read_me(user: CurrentUser) -> User:
    return user
