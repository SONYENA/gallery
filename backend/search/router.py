from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser, OptionalUser
from search import service
from search.schemas import ArtistResults, ExhibitionResults, KeywordsResponse, SearchResponse

router = APIRouter(prefix="/search", tags=["검색"])

DbSession = Annotated[Session, Depends(get_db)]
Q = Annotated[str, Query(min_length=1, max_length=50, description="검색어. #바다처럼 #로 시작하면 태그로만 찾습니다")]
UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
INVALID = {422: {"model": ErrorResponse, "description": "검색어가 비어 있음"}}


@router.get(
    "",
    response_model=SearchResponse,
    summary="통합 검색 (06)",
    description=(
        "전시·작가·태그를 한 번에 찾습니다. 섹션마다 `limit`개씩 주고, 더 보려면 "
        "`/search/exhibitions`, `/search/artists`를 씁니다. "
        "전시는 제목·부제·소개·작가 이름·작품 제목·태그로 찾고, 전체 공개 전시만 인기순으로 나옵니다. "
        "로그인했으면 최근 검색어에 저장됩니다."
    ),
    responses=UNAUTHORIZED | INVALID,
)
def search(
    q: Q, viewer: OptionalUser, db: DbSession, limit: Annotated[int, Query(ge=1, le=30)] = 10
) -> SearchResponse:
    return service.search(db, viewer, q, limit)


@router.get(
    "/exhibitions",
    response_model=ExhibitionResults,
    summary="전시 검색 더보기",
    responses=UNAUTHORIZED | INVALID,
)
def search_exhibitions(
    q: Q,
    viewer: OptionalUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ExhibitionResults:
    return service.search_exhibitions(db, viewer, q, limit, offset)


@router.get(
    "/artists",
    response_model=ArtistResults,
    summary="작가 검색 더보기",
    description="아이디·닉네임으로 찾습니다. 아이디가 똑같은 사람이 먼저, 그다음 이웃이 많은 순입니다.",
    responses=INVALID,
)
def search_artists(
    q: Q,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ArtistResults:
    return service.search_artists(db, q, limit, offset)


@router.get(
    "/recent",
    response_model=KeywordsResponse,
    summary="최근 검색어 (06)",
    description="최근에 검색한 순서로 10개까지.",
    responses=UNAUTHORIZED,
)
def recent(user: CurrentUser, db: DbSession) -> KeywordsResponse:
    return service.recent(db, user)


@router.delete(
    "/recent",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="최근 검색어 지우기 (06 ×)",
    description="`q`를 주면 그 검색어만, 안 주면 전부 지웁니다.",
    responses=UNAUTHORIZED,
)
def delete_recent(
    user: CurrentUser,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=50, description="지울 검색어")] = None,
) -> None:
    service.delete_recent(db, user, q)


@router.get(
    "/suggestions",
    response_model=KeywordsResponse,
    summary="추천 검색어 (06)",
    description="최근 7일 동안 여러 사람(2명 이상)이 검색한 말을 많이 찾은 순으로, 모자라면 인기 태그로 채워 5개.",
)
def suggestions(db: DbSession) -> KeywordsResponse:
    return service.suggestions(db)
