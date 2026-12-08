from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from artworks import service
from artworks.schemas import (
    ArtworkBulkCreateRequest,
    ArtworkCreateRequest,
    ArtworkImportRequest,
    ArtworkListResponse,
    ArtworkResponse,
    ArtworkStyleRequest,
    ArtworkUpdateRequest,
    MyArtworksResponse,
)
from core.database import get_db
from core.exceptions import ErrorResponse
from exhibitions import service as exhibitions
from login.dependencies import CurrentUser, OptionalUser

router = APIRouter(tags=["작품"])

DbSession = Annotated[Session, Depends(get_db)]
ExhibitionId = Annotated[int, Path(description="전시회 id")]
ArtworkId = Annotated[int, Path(description="작품 id")]
ShareSlug = Annotated[
    str | None,
    Query(max_length=20, description="링크 공개 전시를 공유 링크(`/e/{share_slug}`)로 본 경우 함께 보냅니다."),
]

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "없거나 볼 권한이 없음"}}
INVALID = {422: {"model": ErrorResponse, "description": "입력값 오류"}}
OWNER_ONLY = UNAUTHORIZED | NOT_FOUND | INVALID


@router.get(
    "/exhibitions/{exhibition_id}/artworks",
    response_model=ArtworkListResponse,
    summary="전시회의 작품 목록",
    description="작품 관리(D1)와 관람 화면에서 씁니다. 전시회를 볼 수 있는 사람만 볼 수 있습니다. 순서(`position`)대로.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def list_artworks(
    exhibition_id: ExhibitionId, viewer: OptionalUser, db: DbSession, share_slug: ShareSlug = None
) -> ArtworkListResponse:
    return ArtworkListResponse(items=service.list_for_exhibition(db, exhibition_id, viewer, share_slug))


@router.post(
    "/exhibitions/{exhibition_id}/artworks",
    response_model=ArtworkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="작품 추가 (D2)",
    description="전시회 맨 뒤에 추가됩니다. 사진은 먼저 `POST /uploads/images`로 올린 뒤 `image_id`를 보냅니다.",
    responses=OWNER_ONLY,
)
def create(
    exhibition_id: ExhibitionId, data: ArtworkCreateRequest, user: CurrentUser, db: DbSession
) -> ArtworkResponse:
    exhibition = exhibitions.get_owned(db, exhibition_id, user)
    return service.to_response(db, service.create(db, user, exhibition, data), user)


@router.post(
    "/exhibitions/{exhibition_id}/artworks/bulk",
    response_model=ArtworkListResponse,
    status_code=status.HTTP_201_CREATED,
    summary="사진 여러 장 한번에 추가 (D1)",
    description=(
        "사진을 먼저 `POST /uploads/images`로 한 장씩 올린 뒤 받은 id들을 보냅니다 (한 번에 30장까지). "
        "사진마다 제목 없는 작품이 보낸 순서대로 맨 뒤에 생깁니다. 제목·설명은 `PATCH /artworks/{id}`로 채웁니다. "
        "하나라도 잘못된 사진이 있으면 아무것도 만들지 않습니다."
    ),
    responses=OWNER_ONLY,
)
def bulk_create(
    exhibition_id: ExhibitionId, data: ArtworkBulkCreateRequest, user: CurrentUser, db: DbSession
) -> ArtworkListResponse:
    exhibition = exhibitions.get_owned(db, exhibition_id, user)
    created = service.bulk_create(db, user, exhibition, data)
    return ArtworkListResponse(items=service.to_responses(db, created, user))


@router.patch(
    "/exhibitions/{exhibition_id}/artworks/style",
    response_model=ArtworkListResponse,
    summary="모든 작품 스타일 한번에 바꾸기 (D1)",
    description="보낸 항목만 이 전시회의 모든 작품에 적용합니다. 작품 하나만 바꾸려면 `PATCH /artworks/{id}/style`.",
    responses=OWNER_ONLY,
)
def update_style_all(
    exhibition_id: ExhibitionId, data: ArtworkStyleRequest, user: CurrentUser, db: DbSession
) -> ArtworkListResponse:
    exhibition = exhibitions.get_owned(db, exhibition_id, user)
    return ArtworkListResponse(items=service.to_responses(db, service.update_style_all(db, exhibition, data), user))


@router.post(
    "/exhibitions/{exhibition_id}/artworks/import",
    response_model=ArtworkListResponse,
    status_code=status.HTTP_201_CREATED,
    summary="내 작품 불러오기 (D4-2)",
    description=(
        "다른 전시회의 내 작품을 **복사**해서 이 전시회 맨 뒤에 붙입니다. "
        "복사본은 원본과 따로 수정·꾸미기할 수 있고, 좋아요는 복사되지 않습니다. 사진 파일은 같은 것을 씁니다."
    ),
    responses=OWNER_ONLY,
)
def import_artworks(
    exhibition_id: ExhibitionId, data: ArtworkImportRequest, user: CurrentUser, db: DbSession
) -> ArtworkListResponse:
    exhibition = exhibitions.get_owned(db, exhibition_id, user)
    copies = service.import_copies(db, user, exhibition, data)
    return ArtworkListResponse(items=service.to_responses(db, copies, user))


@router.get(
    "/users/me/artworks",
    response_model=MyArtworksResponse,
    summary="내 작품 목록 (불러오기용)",
    description="모든 전시회의 내 작품. 지금 편집 중인 전시회는 `exclude_exhibition_id`로 뺄 수 있습니다.",
    responses=UNAUTHORIZED,
)
def list_mine(
    user: CurrentUser,
    db: DbSession,
    exclude_exhibition_id: Annotated[int | None, Query(description="제외할 전시회 id")] = None,
) -> MyArtworksResponse:
    return service.list_mine(db, user, exclude_exhibition_id)


@router.get(
    "/artworks/{artwork_id}",
    response_model=ArtworkResponse,
    summary="작품 상세 (10-4)",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def get(
    artwork_id: ArtworkId, viewer: OptionalUser, db: DbSession, share_slug: ShareSlug = None
) -> ArtworkResponse:
    return service.to_response(db, service.get_viewable(db, artwork_id, viewer, share_slug), viewer)


@router.patch(
    "/artworks/{artwork_id}",
    response_model=ArtworkResponse,
    summary="작품 정보 수정",
    description="보낸 항목만 바뀌고, null이나 빈 글자를 보내면 비웁니다. 사진·태그는 비울 수 없습니다 (태그를 모두 지우려면 `[]`).",
    responses=OWNER_ONLY,
)
def update(artwork_id: ArtworkId, data: ArtworkUpdateRequest, user: CurrentUser, db: DbSession) -> ArtworkResponse:
    artwork, exhibition = service.get_owned(db, artwork_id, user)
    return service.to_response(db, service.update(db, user, artwork, exhibition, data), user)


@router.patch(
    "/artworks/{artwork_id}/style",
    response_model=ArtworkResponse,
    summary="작품 꾸미기 (D3)",
    description=(
        "보낸 항목만 바뀝니다. \"초기화\"는 기본값 "
        "`{\"frame\": \"none\", \"mat\": \"none\", \"caption_position\": \"bottom\", "
        "\"display_size\": \"medium\", \"spotlight\": false}`을 보내면 됩니다."
    ),
    responses=OWNER_ONLY,
)
def update_style(
    artwork_id: ArtworkId, data: ArtworkStyleRequest, user: CurrentUser, db: DbSession
) -> ArtworkResponse:
    artwork, exhibition = service.get_owned(db, artwork_id, user)
    return service.to_response(db, service.update_style(db, artwork, exhibition, data), user)


@router.delete(
    "/artworks/{artwork_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="작품 삭제",
    description="뒤쪽 작품의 순서 번호가 하나씩 당겨집니다. 발행한 전시회의 마지막 작품은 지울 수 없습니다.",
    responses=OWNER_ONLY,
)
def delete(artwork_id: ArtworkId, user: CurrentUser, db: DbSession) -> None:
    artwork, exhibition = service.get_owned(db, artwork_id, user)
    service.delete(db, artwork, exhibition)
