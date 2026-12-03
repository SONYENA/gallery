from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from follows import service
from follows.schemas import FollowListResponse, FollowResponse
from login.dependencies import CurrentUser

router = APIRouter(prefix="/users", tags=["이웃"])

DbSession = Annotated[Session, Depends(get_db)]
UserId = Annotated[int, Path(description="사용자 id")]
Limit = Annotated[int, Query(ge=1, le=100, description="한 번에 받을 개수")]
Offset = Annotated[int, Query(ge=0, description="건너뛸 개수 (다음 페이지: offset + limit)")]

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "없는 사용자"}}


@router.put(
    "/{user_id}/follow",
    response_model=FollowResponse,
    summary="이웃 추가",
    description="이미 이웃이어도 200입니다. 나 자신은 추가할 수 없습니다 (422 `CANNOT_FOLLOW_SELF`).",
    responses=UNAUTHORIZED | NOT_FOUND | {422: {"model": ErrorResponse, "description": "나 자신"}},
)
def follow(user_id: UserId, user: CurrentUser, db: DbSession) -> FollowResponse:
    return service.follow(db, user, user_id)


@router.delete(
    "/{user_id}/follow",
    response_model=FollowResponse,
    summary="이웃 취소",
    description="이웃이 아니어도 200입니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def unfollow(user_id: UserId, user: CurrentUser, db: DbSession) -> FollowResponse:
    return service.unfollow(db, user, user_id)


@router.get(
    "/{user_id}/following",
    response_model=FollowListResponse,
    summary="이웃 목록 (C8)",
    description="이 사람이 이웃으로 추가한 사람들. 최근에 추가한 순서. 내 목록은 내 id로 조회합니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def list_following(
    user_id: UserId, user: CurrentUser, db: DbSession, limit: Limit = 20, offset: Offset = 0
) -> FollowListResponse:
    return service.list_following(db, user, user_id, limit, offset)


@router.get(
    "/{user_id}/followers",
    response_model=FollowListResponse,
    summary="나를 추가한 이웃 목록 (C8-2)",
    description="이 사람을 이웃으로 추가한 사람들. `is_following`으로 맞이웃 여부를 알 수 있습니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def list_followers(
    user_id: UserId, user: CurrentUser, db: DbSession, limit: Limit = 20, offset: Offset = 0
) -> FollowListResponse:
    return service.list_followers(db, user, user_id, limit, offset)
