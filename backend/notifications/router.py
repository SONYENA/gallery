from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from notifications import service
from notifications.schemas import NotificationListResponse, UnreadCountResponse
from notifications.types import Category

router = APIRouter(prefix="/notifications", tags=["알림"])

DbSession = Annotated[Session, Depends(get_db)]
UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
CategoryQuery = Annotated[
    Category | None,
    Query(description="비우면 전체. exhibition 전시 · like 좋아요 · guestbook 방명록 · follow 이웃 · comment 작품 댓글"),
]


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="알림 목록 (15)",
    description="최근 순. 좋아요는 같은 대상끼리 묶여서 \"soo님 외 3명\"으로 보입니다 (읽기 전까지).",
    responses=UNAUTHORIZED,
)
def list_notifications(
    user: CurrentUser,
    db: DbSession,
    category: CategoryQuery = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> NotificationListResponse:
    return service.list_mine(db, user, category, limit, offset)


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="안 읽은 알림 수",
    description="알림 종 아이콘의 빨간 점용. 30초쯤마다 불러 주세요.",
    responses=UNAUTHORIZED,
)
def unread_count(user: CurrentUser, db: DbSession) -> UnreadCountResponse:
    return UnreadCountResponse(unread_count=service.unread_count(db, user))


@router.post(
    "/read-all",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="모두 읽음",
    description="`category`를 주면 그 종류만 읽음 처리합니다.",
    responses=UNAUTHORIZED,
)
def read_all(user: CurrentUser, db: DbSession, category: CategoryQuery = None) -> None:
    service.read_all(db, user, category)


@router.post(
    "/{notification_id}/read",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="알림 하나 읽음 (눌렀을 때)",
    responses=UNAUTHORIZED | {404: {"model": ErrorResponse, "description": "없는 알림"}},
)
def read_one(
    notification_id: Annotated[int, Path(description="알림 id")], user: CurrentUser, db: DbSession
) -> None:
    service.read_one(db, user, notification_id)
