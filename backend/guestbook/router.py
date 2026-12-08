from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from guestbook import service
from guestbook.schemas import (
    GuestbookCreateRequest,
    GuestbookEntryResponse,
    GuestbookListResponse,
    GuestbookUpdateRequest,
)
from likes.schemas import LikeResponse
from login.dependencies import CurrentUser, OptionalUser

router = APIRouter(tags=["방명록"])

DbSession = Annotated[Session, Depends(get_db)]
ExhibitionId = Annotated[int, Path(description="전시회 id")]
EntryId = Annotated[int, Path(description="방명록 글 id")]
ShareSlug = Annotated[
    str | None,
    Query(max_length=20, description="링크 공개 전시를 공유 링크(`/e/{share_slug}`)로 본 경우 함께 보냅니다."),
]

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "없거나 볼 권한이 없음"}}


@router.get(
    "/exhibitions/{exhibition_id}/guestbook",
    response_model=GuestbookListResponse,
    summary="방명록 목록 (10-3, 12)",
    description=(
        "로그인하지 않아도 볼 수 있습니다. 10-3 미리보기는 `limit=1`로 부르면 됩니다. "
        "'방명록 허용'이 꺼진 전시회는 작가 본인이 아니면 빈 목록입니다."
    ),
    responses=UNAUTHORIZED | NOT_FOUND,
)
def list_entries(
    exhibition_id: ExhibitionId,
    viewer: OptionalUser,
    db: DbSession,
    sort: Annotated[Literal["latest", "likes"], Query(description="latest 최신순 · likes 좋아요순")] = "latest",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    share_slug: ShareSlug = None,
) -> GuestbookListResponse:
    return service.list_entries(db, exhibition_id, viewer, sort, limit, offset, share_slug)


@router.post(
    "/exhibitions/{exhibition_id}/guestbook",
    response_model=GuestbookEntryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="방명록 남기기 (12)",
    description="발행한 전시회에만 남길 수 있습니다. '방명록 허용'이 꺼져 있으면 422 `GUESTBOOK_DISABLED`.",
    responses=UNAUTHORIZED | NOT_FOUND | {422: {"model": ErrorResponse, "description": "입력값 오류 또는 방명록 꺼짐"}},
)
def create(
    exhibition_id: ExhibitionId,
    data: GuestbookCreateRequest,
    user: CurrentUser,
    db: DbSession,
    share_slug: ShareSlug = None,
) -> GuestbookEntryResponse:
    return service.create(db, user, exhibition_id, data, share_slug)


@router.patch(
    "/guestbook/{entry_id}",
    response_model=GuestbookEntryResponse,
    summary="방명록 수정",
    description="내가 쓴 글만 고칠 수 있습니다 (응답의 `can_edit`). 수정하면 `edited_at`이 채워집니다.",
    responses=UNAUTHORIZED | NOT_FOUND | {422: {"model": ErrorResponse, "description": "입력값 오류"}},
)
def update(entry_id: EntryId, data: GuestbookUpdateRequest, user: CurrentUser, db: DbSession) -> GuestbookEntryResponse:
    return service.update(db, user, entry_id, data)


@router.delete(
    "/guestbook/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="방명록 삭제",
    description="글쓴이 또는 전시 작가만 지울 수 있습니다 (응답의 `can_delete`).",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def delete(entry_id: EntryId, user: CurrentUser, db: DbSession) -> None:
    service.delete(db, user, entry_id)


@router.put(
    "/guestbook/{entry_id}/like",
    response_model=LikeResponse,
    summary="방명록 좋아요",
    description="이미 눌렀어도 200입니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def like(entry_id: EntryId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None) -> LikeResponse:
    return service.like(db, user, entry_id, share_slug)


@router.delete(
    "/guestbook/{entry_id}/like",
    response_model=LikeResponse,
    summary="방명록 좋아요 취소",
    description="누르지 않았어도 200입니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def unlike(entry_id: EntryId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None) -> LikeResponse:
    return service.unlike(db, user, entry_id, share_slug)
