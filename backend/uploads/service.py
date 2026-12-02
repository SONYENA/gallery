import uuid
from dataclasses import dataclass
from io import BytesIO
from typing import BinaryIO

from fastapi import status
from PIL import Image as PILImage
from PIL import ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from core.storage import get_storage
from uploads import repository
from uploads.models import Image

MAX_BYTES = 10 * 1024 * 1024
# 작은 파일로 메모리를 크게 차지하게 만드는 이미지(압축 폭탄)를 막는다.
MAX_PIXELS = 40_000_000
# Pillow 형식 이름 → (확장자, Content-Type)
FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}


@dataclass
class ProcessedImage:
    data: bytes
    extension: str
    content_type: str
    width: int
    height: int


def _invalid(code: str, message: str) -> AppError:
    return AppError(status.HTTP_422_UNPROCESSABLE_CONTENT, code, message, field="file")


def _process(raw: bytes) -> ProcessedImage:
    """이미지인지 실제로 열어서 확인하고, 위치 정보 등 메타데이터를 지운 사본을 만든다."""
    try:
        with PILImage.open(BytesIO(raw)) as source:
            fmt = source.format
            if fmt not in FORMATS:
                raise _invalid(
                    "UNSUPPORTED_IMAGE", "JPG, PNG, WEBP 이미지만 올릴 수 있습니다."
                )
            # 픽셀을 읽기 전에 크기부터 확인한다.
            if source.width * source.height > MAX_PIXELS:
                raise _invalid("IMAGE_TOO_LARGE", "이미지 해상도가 너무 큽니다.")
            # 휴대폰 사진은 회전 정보를 EXIF에 담으므로, 지우기 전에 실제로 돌려 둔다.
            image = ImageOps.exif_transpose(source)
            # 색감이 바뀌지 않도록 색 프로필(ICC)만 남기고 EXIF(GPS 위치 등)는 버린다.
            options: dict = {"icc_profile": source.info.get("icc_profile")}
    except AppError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, PILImage.DecompressionBombError):
        raise _invalid("INVALID_IMAGE", "이미지 파일을 읽을 수 없습니다.") from None

    if fmt == "JPEG":
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        options |= {"quality": 95, "subsampling": 0}
    elif fmt == "WEBP":
        options |= {"quality": 95}

    buffer = BytesIO()
    image.save(buffer, format=fmt, **options)
    extension, content_type = FORMATS[fmt]
    return ProcessedImage(
        buffer.getvalue(), extension, content_type, image.width, image.height
    )


def upload_image(db: Session, owner_id: int, file: BinaryIO) -> Image:
    raw = file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise _invalid("FILE_TOO_LARGE", "10MB 이하의 이미지만 올릴 수 있습니다.")

    processed = _process(raw)
    storage = get_storage()
    key = f"images/{uuid.uuid4().hex}.{processed.extension}"
    storage.save(key, processed.data)
    try:
        return repository.create(
            db,
            Image(
                owner_id=owner_id,
                storage_key=key,
                content_type=processed.content_type,
                width=processed.width,
                height=processed.height,
                size_bytes=len(processed.data),
            ),
        )
    except Exception:
        # DB 저장에 실패하면 파일만 남지 않도록 지운다.
        db.rollback()
        storage.delete(key)
        raise


def get_owned_image(db: Session, image_id: int, owner_id: int, field: str) -> Image:
    """다른 앱이 이미지 id를 받을 때, 본인이 올린 이미지인지 확인한다."""
    image = repository.get_owned(db, image_id, owner_id)
    if image is None:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "IMAGE_NOT_FOUND",
            "이미지를 찾을 수 없습니다. 먼저 이미지를 업로드해 주세요.",
            field=field,
        )
    return image
