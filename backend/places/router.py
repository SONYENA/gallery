from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query

from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from places import service
from places.schemas import PlaceSearchResponse

router = APIRouter(prefix="/places", tags=["장소"])


@router.get(
    "/search",
    response_model=PlaceSearchResponse,
    summary="장소 검색",
    description=(
        "카카오 키워드 검색으로 전시 장소를 찾습니다 (최대 15개). "
        "고른 장소의 이름·주소·좌표는 전시회 기본 정보에 함께 저장합니다."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "인증 실패"},
        422: {"model": ErrorResponse, "description": "검색어 없음"},
        502: {"model": ErrorResponse, "description": "카카오 검색 실패"},
        503: {"model": ErrorResponse, "description": "서버에 카카오 키가 설정되지 않음"},
    },
)
def search_places(
    q: Annotated[str, Query(min_length=1, max_length=100, description="검색어")],
    _: CurrentUser,
    client: Annotated[httpx.Client, Depends(service.get_http_client)],
) -> PlaceSearchResponse:
    # 로그인한 사용자만 쓸 수 있게 해서 카카오 API 호출 한도를 보호한다.
    query = q.strip()
    return PlaceSearchResponse(items=service.search(client, query) if query else [])
