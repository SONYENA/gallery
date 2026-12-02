from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from login.dependencies import CurrentUser
from uploads import service
from uploads.models import Image
from uploads.schemas import ImageResponse
from uploads.service import MAX_BYTES

router = APIRouter(prefix="/uploads", tags=["업로드"])


@router.post(
    "/images",
    response_model=ImageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="이미지 업로드",
    description=(
        f"JPG·PNG·WEBP, {MAX_BYTES // 1024 // 1024}MB 이하. "
        "응답의 `id`를 프로필 사진·전시회 대표 이미지·작품 사진 API에 넘기세요. "
        "사진의 위치 정보(EXIF)는 저장하지 않습니다."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "인증 실패"},
        422: {"model": ErrorResponse, "description": "이미지가 아니거나 너무 큼"},
    },
)
def upload_image(
    file: UploadFile,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> Image:
    # 이미지 처리는 CPU를 쓰므로 일반 함수로 두어 별도 스레드에서 실행되게 한다.
    return service.upload_image(db, user.id, file.file)
