from typing import Annotated

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from recommendations import service
from recommendations.schemas import RecommendRequest, RecommendResponse

router = APIRouter(tags=["AI 추천"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/recommendations",
    response_model=RecommendResponse,
    summary="AI 전시 추천 (07, 08)",
    description=(
        "원하는 전시 설명(`query`)과 분위기(`moods`)로 공개 전시 3개를 추천합니다. 둘 중 하나는 있어야 합니다. "
        "'다시 추천받기'는 이미 받은 전시 id를 `exclude_ids`에 넣어 다시 부릅니다. "
        "AI(Gemini)를 쓸 수 없으면(키 없음, 응답 실패) 단어 매칭으로 대신 추천하고 `source: \"keyword\"`가 됩니다. "
        "한 사람당 1분에 5번까지 (넘으면 429)."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "인증 실패"},
        422: {"model": ErrorResponse, "description": "입력값 오류"},
        429: {"model": ErrorResponse, "description": "너무 자주 요청함"},
    },
)
def recommend(
    data: RecommendRequest,
    user: CurrentUser,
    db: DbSession,
    client: Annotated[httpx.Client, Depends(service.get_http_client)],
) -> RecommendResponse:
    return service.recommend(db, user, data, client)
