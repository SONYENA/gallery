from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from blocks import service
from blocks.schemas import BlocksResponse, BlocksSaveRequest
from core.database import get_db
from core.exceptions import ErrorResponse
from exhibitions import service as exhibitions
from login.dependencies import CurrentUser, OptionalUser

router = APIRouter(tags=["전시 구성"])

DbSession = Annotated[Session, Depends(get_db)]
ExhibitionId = Annotated[int, Path(description="전시회 id")]
ShareSlug = Annotated[
    str | None,
    Query(max_length=20, description="링크 공개 전시를 공유 링크(`/e/{share_slug}`)로 본 경우 함께 보냅니다."),
]

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "없는 전시회이거나 볼 권한이 없음"}}


@router.get(
    "/exhibitions/{exhibition_id}/blocks",
    response_model=BlocksResponse,
    summary="전시 구성 (D4, 10-1 ~ 10-3)",
    description=(
        "관람 순서대로 작품·글·구분선 블록을 줍니다. 편집 화면과 관람 화면에서 같이 씁니다. "
        "작품의 자세한 정보(설명, 크기, 꾸미기)는 `GET /exhibitions/{id}/artworks`와 id로 맞춰 씁니다."
    ),
    responses=UNAUTHORIZED | NOT_FOUND,
)
def get_blocks(
    exhibition_id: ExhibitionId, viewer: OptionalUser, db: DbSession, share_slug: ShareSlug = None
) -> BlocksResponse:
    return service.to_response(db, exhibitions.get_viewable(db, exhibition_id, viewer, share_slug))


@router.put(
    "/exhibitions/{exhibition_id}/blocks",
    response_model=BlocksResponse,
    summary="전시 구성 저장 (D4, D1 순서 관리)",
    description=(
        "전체 블록을 관람 순서대로 보냅니다 (기존 구성을 통째로 바꿉니다). "
        "전시의 작품은 모두 한 번씩 들어 있어야 하고 (아니면 422 `BLOCKS_ARTWORKS_MISMATCH`), "
        "블록 순서대로 작품 번호가 다시 매겨집니다. "
        "글 내용은 마크다운(`**굵게**`, `*기울임*`, `[링크](https://...)`)이고 링크는 http/https만 됩니다."
    ),
    responses=UNAUTHORIZED | NOT_FOUND | {422: {"model": ErrorResponse, "description": "입력값 오류"}},
)
def save_blocks(
    exhibition_id: ExhibitionId, data: BlocksSaveRequest, user: CurrentUser, db: DbSession
) -> BlocksResponse:
    return service.save(db, exhibitions.get_owned(db, exhibition_id, user), data)
