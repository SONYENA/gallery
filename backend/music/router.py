from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from music import service
from music.schemas import MusicListResponse

router = APIRouter(prefix="/music", tags=["배경음악"])


@router.get(
    "/tracks",
    response_model=MusicListResponse,
    summary="배경음악 목록",
    description=(
        "장르별 배경음악 목록입니다 (화면 C4-2). "
        "\"음악 없음\"은 곡이 아니라 선택 안 함(null)으로 처리합니다. "
        "CC 라이선스 곡이므로 재생하는 화면에 곡 제목·아티스트·라이선스를 표시해야 합니다."
    ),
    responses={401: {"model": ErrorResponse, "description": "인증 실패"}},
)
def list_tracks(_: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> MusicListResponse:
    return service.list_tracks(db)
