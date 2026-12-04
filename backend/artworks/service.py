from datetime import UTC, datetime

from fastapi import status
from sqlalchemy.orm import Session

from artworks import repository
from artworks.models import Artwork
from artworks.options import MAX_ARTWORKS_PER_EXHIBITION
from artworks.schemas import (
    ArtworkBulkCreateRequest,
    ArtworkCreateRequest,
    ArtworkImageResponse,
    ArtworkImportRequest,
    ArtworkResponse,
    ArtworkStyleRequest,
    ArtworkStyleResponse,
    ArtworkUpdateRequest,
    MyArtworkItem,
    MyArtworksResponse,
)
from core.exceptions import AppError
from exhibitions import service as exhibitions
from exhibitions import repository as exhibition_repository
from exhibitions.models import Exhibition
from blocks import repository as blocks
from comments import repository as comments
from likes import repository as likes
from uploads.service import get_owned_image
from users.models import User

INFO_FIELDS = ("title", "description", "year", "medium", "width_cm", "height_cm")
STYLE_FIELDS = ("frame", "mat", "caption_position", "display_size", "spotlight")


def _not_found() -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, "ARTWORK_NOT_FOUND", "작품을 찾을 수 없습니다.")


def _touch(exhibition: Exhibition) -> None:
    # 내 전시회 목록이 "최근 수정 순"이라, 작품이 바뀌어도 전시회가 수정된 것으로 본다.
    exhibition.updated_at = datetime.now(UTC)


def _visible_comment_count(exhibition: Exhibition, viewer: User | None, count: int) -> int:
    """'작품 댓글 허용'을 끄면 작가 본인만 기존 댓글을 볼 수 있다 (comments.service.is_visible과 같은 규칙)."""
    if exhibition.allow_artwork_comments or (viewer is not None and viewer.id == exhibition.owner_id):
        return count
    return 0


def to_responses(db: Session, artworks: list[Artwork], viewer: User | None) -> list[ArtworkResponse]:
    ids = [a.id for a in artworks]
    like_counts = likes.artwork_like_counts(db, ids)
    liked = likes.liked_artwork_ids(db, viewer.id, ids) if viewer is not None else set()
    comment_counts = comments.count_by_artworks(db, ids)
    responses = []
    for artwork in artworks:
        exhibition = exhibition_repository.get(db, artwork.exhibition_id)
        responses.append(
            ArtworkResponse(
                id=artwork.id,
                exhibition_id=artwork.exhibition_id,
                position=artwork.position,
                image=ArtworkImageResponse.model_validate(artwork.image),
                title=artwork.title,
                description=artwork.description,
                year=artwork.year,
                medium=artwork.medium,
                width_cm=artwork.width_cm,
                height_cm=artwork.height_cm,
                tags=[tag.name for tag in artwork.tags],
                style=ArtworkStyleResponse.model_validate(artwork),
                like_count=exhibitions.visible_like_count(
                    exhibition, viewer, like_counts.get(artwork.id, 0)
                ),
                is_liked=artwork.id in liked,
                comment_count=_visible_comment_count(exhibition, viewer, comment_counts.get(artwork.id, 0)),
                created_at=artwork.created_at,
                updated_at=artwork.updated_at,
            )
        )
    return responses


def to_response(db: Session, artwork: Artwork, viewer: User | None) -> ArtworkResponse:
    return to_responses(db, [artwork], viewer)[0]


# ---------- 권한 ----------


def get_viewable(
    db: Session, artwork_id: int, viewer: User | None, share_slug: str | None = None
) -> Artwork:
    artwork = repository.get(db, artwork_id)
    if artwork is None:
        raise _not_found()
    try:
        # 작품은 속한 전시회를 볼 수 있는 사람만 볼 수 있다.
        exhibitions.get_viewable(db, artwork.exhibition_id, viewer, share_slug)
    except AppError:
        raise _not_found() from None
    return artwork


def get_owned(db: Session, artwork_id: int, user: User) -> tuple[Artwork, Exhibition]:
    artwork = repository.get(db, artwork_id)
    if artwork is None:
        raise _not_found()
    try:
        exhibition = exhibitions.get_owned(db, artwork.exhibition_id, user)
    except AppError:
        raise _not_found() from None
    return artwork, exhibition


def _ensure_room(db: Session, exhibition: Exhibition, adding: int) -> None:
    if repository.count_by_exhibition(db, exhibition.id) + adding > MAX_ARTWORKS_PER_EXHIBITION:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "TOO_MANY_ARTWORKS",
            f"작품은 전시회당 {MAX_ARTWORKS_PER_EXHIBITION}점까지 등록할 수 있습니다.",
        )


# ---------- 조회 ----------


def list_for_exhibition(
    db: Session, exhibition_id: int, viewer: User | None, share_slug: str | None = None
) -> list[ArtworkResponse]:
    exhibition = exhibitions.get_viewable(db, exhibition_id, viewer, share_slug)
    return to_responses(db, repository.list_by_exhibition(db, exhibition.id), viewer)


def list_mine(db: Session, user: User, exclude_exhibition_id: int | None) -> MyArtworksResponse:
    return MyArtworksResponse(
        items=[
            MyArtworkItem(
                id=artwork.id,
                title=artwork.title,
                image_url=artwork.image.url,
                year=artwork.year,
                medium=artwork.medium,
                exhibition_id=exhibition.id,
                exhibition_title=exhibition.title,
            )
            for artwork, exhibition in repository.list_owned(db, user.id, exclude_exhibition_id)
        ]
    )


# ---------- 추가·수정·삭제 ----------


def _blank_to_none(value):
    # 빈 글자는 비운 것으로 본다.
    return None if value == "" else value


def create(db: Session, user: User, exhibition: Exhibition, data: ArtworkCreateRequest) -> Artwork:
    _ensure_room(db, exhibition, 1)
    artwork = Artwork(
        exhibition_id=exhibition.id,
        position=repository.next_position(db, exhibition.id),
        image=get_owned_image(db, data.image_id, user.id, "image_id"),
        **{name: _blank_to_none(getattr(data, name)) for name in INFO_FIELDS},
    )
    db.add(artwork)
    db.flush()
    repository.set_tags(db, artwork, data.tags)
    blocks.append_artwork(db, exhibition.id, artwork.id)
    _touch(exhibition)
    db.commit()
    return artwork


def update(
    db: Session, user: User, artwork: Artwork, exhibition: Exhibition, data: ArtworkUpdateRequest
) -> Artwork:
    fields = data.model_fields_set
    for name in INFO_FIELDS:
        if name in fields:
            setattr(artwork, name, _blank_to_none(getattr(data, name)))
    if "image_id" in fields:
        artwork.image = get_owned_image(db, data.image_id, user.id, "image_id")
    if "tags" in fields:
        repository.set_tags(db, artwork, data.tags)
    _touch(exhibition)
    db.commit()
    return artwork


def bulk_create(
    db: Session, user: User, exhibition: Exhibition, data: ArtworkBulkCreateRequest
) -> list[Artwork]:
    """사진 여러 장으로 제목 없는 작품을 한 번에 만든다 (D1). 하나라도 잘못되면 아무것도 만들지 않는다."""
    image_ids = list(dict.fromkeys(data.image_ids))
    _ensure_room(db, exhibition, len(image_ids))
    images = [get_owned_image(db, image_id, user.id, "image_ids") for image_id in image_ids]
    position = repository.next_position(db, exhibition.id)
    created = []
    for offset, image in enumerate(images):
        artwork = Artwork(exhibition_id=exhibition.id, position=position + offset, image=image)
        db.add(artwork)
        db.flush()
        blocks.append_artwork(db, exhibition.id, artwork.id)
        created.append(artwork)
    _touch(exhibition)
    db.commit()
    return created


def update_style_all(db: Session, exhibition: Exhibition, data: ArtworkStyleRequest) -> list[Artwork]:
    """모든 작품 스타일 한번에 바꾸기 (D1). 보낸 항목만 모든 작품에 적용한다."""
    artworks = repository.list_by_exhibition(db, exhibition.id)
    for artwork in artworks:
        for name in data.model_fields_set:
            setattr(artwork, name, getattr(data, name))
    _touch(exhibition)
    db.commit()
    return artworks


def update_style(db: Session, artwork: Artwork, exhibition: Exhibition, data: ArtworkStyleRequest) -> Artwork:
    for name in data.model_fields_set:
        setattr(artwork, name, getattr(data, name))
    _touch(exhibition)
    db.commit()
    return artwork


def delete(db: Session, artwork: Artwork, exhibition: Exhibition) -> None:
    # 발행한 전시는 작품이 1점 이상 있어야 한다.
    if exhibition.status in ("published", "scheduled") and repository.count_by_exhibition(db, exhibition.id) <= 1:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "LAST_ARTWORK",
            "발행한 전시회에는 작품이 1점 이상 있어야 합니다.",
        )
    position = artwork.position
    db.delete(artwork)
    db.flush()
    repository.shift_positions_after(db, exhibition.id, position)
    _touch(exhibition)
    db.commit()


def import_copies(
    db: Session, user: User, exhibition: Exhibition, data: ArtworkImportRequest
) -> list[Artwork]:
    """다른 전시회의 내 작품을 복사해 이 전시회 끝에 붙인다. 좋아요는 복사하지 않는다."""
    ids = list(dict.fromkeys(data.artwork_ids))
    sources = {a.id: a for a in repository.list_owned_by_ids(db, user.id, ids)}
    missing = [i for i in ids if i not in sources]
    if missing:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "ARTWORK_NOT_FOUND",
            "불러올 수 없는 작품이 있습니다.",
            field="artwork_ids",
        )
    _ensure_room(db, exhibition, len(ids))

    position = repository.next_position(db, exhibition.id)
    copies = []
    for offset, artwork_id in enumerate(ids):
        source = sources[artwork_id]
        copy = Artwork(
            exhibition_id=exhibition.id,
            position=position + offset,
            image_id=source.image_id,
            **{name: getattr(source, name) for name in INFO_FIELDS + STYLE_FIELDS},
        )
        db.add(copy)
        db.flush()
        repository.set_tags(db, copy, [tag.name for tag in source.tags])
        blocks.append_artwork(db, exhibition.id, copy.id)
        copies.append(copy)
    _touch(exhibition)
    db.commit()
    return copies
