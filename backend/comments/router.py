from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from comments import service
from comments.schemas import (
    CommentCreateRequest,
    CommentListResponse,
    CommentResponse,
    CommentUpdateRequest,
    ReplyListResponse,
)
from core.database import get_db
from core.exceptions import ErrorResponse
from likes.schemas import LikeResponse
from login.dependencies import CurrentUser, OptionalUser

router = APIRouter(tags=["작품 댓글"])

DbSession = Annotated[Session, Depends(get_db)]
ArtworkId = Annotated[int, Path(description="작품 id")]
CommentId = Annotated[int, Path(description="댓글 id")]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
ShareSlug = Annotated[
    str | None,
    Query(max_length=20, description="링크 공개 전시를 공유 링크(`/e/{share_slug}`)로 본 경우 함께 보냅니다."),
]

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "없거나 볼 권한이 없음"}}
INVALID = {422: {"model": ErrorResponse, "description": "입력값 오류"}}


@router.get(
    "/artworks/{artwork_id}/comments",
    response_model=CommentListResponse,
    summary="작품 댓글 목록 (10-5)",
    description=(
        "최상위 댓글만 주고, 각 댓글의 답글 수(`reply_count`)를 함께 줍니다. "
        "답글은 `GET /comments/{id}/replies`로 불러옵니다. "
        "'작품 댓글 허용'이 꺼진 전시회는 작가 본인이 아니면 빈 목록입니다."
    ),
    responses=UNAUTHORIZED | NOT_FOUND,
)
def list_comments(
    artwork_id: ArtworkId,
    viewer: OptionalUser,
    db: DbSession,
    sort: Annotated[Literal["latest", "likes"], Query(description="latest 최신순 · likes 좋아요순")] = "latest",
    limit: Limit = 20,
    offset: Offset = 0,
    share_slug: ShareSlug = None,
) -> CommentListResponse:
    return service.list_comments(db, artwork_id, viewer, sort, limit, offset, share_slug)


@router.get(
    "/comments/{comment_id}/replies",
    response_model=ReplyListResponse,
    summary="답글 목록 (10-7 '답글 2개 보기')",
    description="오래된 답글부터 줍니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def list_replies(
    comment_id: CommentId,
    viewer: OptionalUser,
    db: DbSession,
    limit: Limit = 50,
    offset: Offset = 0,
    share_slug: ShareSlug = None,
) -> ReplyListResponse:
    return service.list_replies(db, comment_id, viewer, limit, offset, share_slug)


@router.post(
    "/artworks/{artwork_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="댓글·답글 남기기 (10-5, 10-6)",
    description=(
        "답글이면 `parent_id`를 보냅니다. 발행한 전시회의 작품에만 남길 수 있고, "
        "'작품 댓글 허용'이 꺼져 있으면 422 `COMMENTS_DISABLED`."
    ),
    responses=UNAUTHORIZED | NOT_FOUND | INVALID,
)
def create(
    artwork_id: ArtworkId,
    data: CommentCreateRequest,
    user: CurrentUser,
    db: DbSession,
    share_slug: ShareSlug = None,
) -> CommentResponse:
    return service.create(db, user, artwork_id, data, share_slug)


@router.patch(
    "/comments/{comment_id}",
    response_model=CommentResponse,
    summary="댓글 수정 (10-7)",
    description="내가 쓴 댓글만 고칠 수 있습니다. 수정하면 `edited_at`이 채워집니다.",
    responses=UNAUTHORIZED | NOT_FOUND | INVALID,
)
def update(comment_id: CommentId, data: CommentUpdateRequest, user: CurrentUser, db: DbSession) -> CommentResponse:
    return service.update(db, user, comment_id, data)


@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="댓글 삭제 (10-7)",
    description=(
        "글쓴이 또는 전시 작가가 지울 수 있습니다. 답글이 달린 댓글은 '삭제된 댓글입니다'로 남고 "
        "(`is_deleted: true`), 마지막 답글까지 지워지면 함께 사라집니다."
    ),
    responses=UNAUTHORIZED | NOT_FOUND,
)
def delete(comment_id: CommentId, user: CurrentUser, db: DbSession) -> None:
    service.delete(db, user, comment_id)


@router.put(
    "/comments/{comment_id}/like",
    response_model=LikeResponse,
    summary="댓글 좋아요",
    description="이미 눌렀어도 200입니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def like(comment_id: CommentId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None) -> LikeResponse:
    return service.like(db, user, comment_id, share_slug)


@router.delete(
    "/comments/{comment_id}/like",
    response_model=LikeResponse,
    summary="댓글 좋아요 취소",
    description="누르지 않았어도 200입니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def unlike(comment_id: CommentId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None) -> LikeResponse:
    return service.unlike(db, user, comment_id, share_slug)
