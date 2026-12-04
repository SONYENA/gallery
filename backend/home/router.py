from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from exhibitions.options import Category
from home import service
from home.schemas import CategoriesResponse, ExhibitionListResponse, HomeResponse
from login.dependencies import OptionalUser

router = APIRouter(tags=["홈"])

DbSession = Annotated[Session, Depends(get_db)]
UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "토큰이 잘못됨 (로그인 없이도 볼 수 있음)"}}


@router.get(
    "/home",
    response_model=HomeResponse,
    summary="홈 (04)",
    description=(
        "이번 주의 추천 전시 1개와 지금 인기 있는 전시회 10개. "
        "인기는 최근 7일 동안 받은 좋아요 수로 정하고, 같으면 전체 좋아요 수, 최근 발행 순입니다. "
        "전체 공개·발행·기간이 끝나지 않은 전시만 나옵니다."
    ),
    responses=UNAUTHORIZED,
)
def home(viewer: OptionalUser, db: DbSession) -> HomeResponse:
    return service.home(db, viewer)


@router.get(
    "/exhibitions",
    response_model=ExhibitionListResponse,
    summary="공개 전시 목록 (04 인기·최신 탭, 05 카테고리)",
    description="전체 공개·발행·기간이 끝나지 않은 전시. `popular`는 최근 7일 좋아요 순, `latest`는 최근 발행 순입니다.",
    responses=UNAUTHORIZED,
)
def list_public(
    viewer: OptionalUser,
    db: DbSession,
    category: Annotated[Category | None, Query(description="비우면 전체")] = None,
    sort: Annotated[Literal["popular", "latest"], Query(description="popular 인기순 · latest 최신순")] = "popular",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ExhibitionListResponse:
    return service.list_public(db, viewer, category, sort, limit, offset)


@router.get(
    "/categories",
    response_model=CategoriesResponse,
    summary="카테고리 (05)",
    description="카테고리 8개를 화면 순서대로. 대표 이미지는 그 카테고리에서 가장 인기 있는 전시의 표지입니다.",
)
def categories(db: DbSession) -> CategoriesResponse:
    return service.categories(db)
