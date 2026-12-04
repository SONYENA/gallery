from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from likes import service
from likes.schemas import LikeResponse
from login.dependencies import CurrentUser

router = APIRouter(tags=["좋아요"])

DbSession = Annotated[Session, Depends(get_db)]
ExhibitionId = Annotated[int, Path(description="전시회 id")]
ArtworkId = Annotated[int, Path(description="작품 id")]
ShareSlug = Annotated[
    str | None,
    Query(max_length=20, description="링크 공개 전시를 공유 링크(`/e/{share_slug}`)로 본 경우 함께 보냅니다."),
]

RESPONSES = {
    401: {"model": ErrorResponse, "description": "인증 실패"},
    404: {"model": ErrorResponse, "description": "없거나 볼 권한이 없음"},
}
LIKE_RESPONSES = RESPONSES | {422: {"model": ErrorResponse, "description": "발행 전 전시회 (`NOT_PUBLISHED`)"}}


@router.put(
    "/exhibitions/{exhibition_id}/like",
    response_model=LikeResponse,
    summary="전시회 좋아요",
    description="이미 눌렀어도 200입니다. 발행한 전시회에만 누를 수 있습니다.",
    responses=LIKE_RESPONSES,
)
def like_exhibition(
    exhibition_id: ExhibitionId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None
) -> LikeResponse:
    return service.like_exhibition(db, user, exhibition_id, share_slug)


@router.delete(
    "/exhibitions/{exhibition_id}/like",
    response_model=LikeResponse,
    summary="전시회 좋아요 취소",
    description="누르지 않았어도 200입니다.",
    responses=RESPONSES,
)
def unlike_exhibition(
    exhibition_id: ExhibitionId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None
) -> LikeResponse:
    return service.unlike_exhibition(db, user, exhibition_id, share_slug)


@router.put(
    "/artworks/{artwork_id}/like",
    response_model=LikeResponse,
    summary="작품 좋아요 (10-4)",
    description="이미 눌렀어도 200입니다. 발행한 전시회의 작품에만 누를 수 있습니다.",
    responses=LIKE_RESPONSES,
)
def like_artwork(
    artwork_id: ArtworkId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None
) -> LikeResponse:
    return service.like_artwork(db, user, artwork_id, share_slug)


@router.delete(
    "/artworks/{artwork_id}/like",
    response_model=LikeResponse,
    summary="작품 좋아요 취소",
    description="누르지 않았어도 200입니다.",
    responses=RESPONSES,
)
def unlike_artwork(
    artwork_id: ArtworkId, user: CurrentUser, db: DbSession, share_slug: ShareSlug = None
) -> LikeResponse:
    return service.unlike_artwork(db, user, artwork_id, share_slug)
