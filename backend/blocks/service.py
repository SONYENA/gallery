from datetime import UTC, datetime

from fastapi import status
from sqlalchemy.orm import Session

from artworks import repository as artworks
from blocks import repository
from blocks.models import ExhibitionBlock
from blocks.schemas import (
    ArtworkBlockInput,
    BlockArtwork,
    BlockDivider,
    BlockResponse,
    BlocksResponse,
    BlocksSaveRequest,
    BlockText,
    TextBlockInput,
)
from core.exceptions import AppError
from exhibitions.models import Exhibition


def to_response(db: Session, exhibition: Exhibition) -> BlocksResponse:
    items = []
    for block in repository.list_by_exhibition(db, exhibition.id):
        artwork = block.artwork
        items.append(
            BlockResponse(
                id=block.id,
                type=block.type,
                artwork=BlockArtwork(
                    id=artwork.id,
                    number=artwork.position,
                    title=artwork.title,
                    image_url=artwork.image.url,
                    year=artwork.year,
                    medium=artwork.medium,
                )
                if block.type == "artwork"
                else None,
                text=BlockText(style=block.text_style, content=block.content, align=block.align)
                if block.type == "text"
                else None,
                divider=BlockDivider(style=block.divider_style) if block.type == "divider" else None,
            )
        )
    return BlocksResponse(intro=exhibition.description, items=items)


def _mismatch(message: str) -> AppError:
    return AppError(
        status.HTTP_422_UNPROCESSABLE_CONTENT, "BLOCKS_ARTWORKS_MISMATCH", message, field="blocks"
    )


def save(db: Session, exhibition: Exhibition, data: BlocksSaveRequest) -> BlocksResponse:
    """전시 구성을 통째로 바꾸고, 블록 순서대로 작품 번호를 다시 매긴다."""
    owned = {a.id: a for a in artworks.list_by_exhibition(db, exhibition.id)}
    sent = [b.artwork_id for b in data.blocks if isinstance(b, ArtworkBlockInput)]
    if len(sent) != len(set(sent)):
        raise _mismatch("같은 작품이 두 번 들어 있습니다.")
    if set(sent) - owned.keys():
        raise _mismatch("이 전시회의 작품이 아닌 것이 들어 있습니다.")
    if owned.keys() - set(sent):
        raise _mismatch("빠진 작품이 있습니다. 작품을 빼려면 작품을 삭제해 주세요.")

    repository.delete_all(db, exhibition.id)
    db.flush()
    number = 0
    for position, block in enumerate(data.blocks, start=1):
        row = ExhibitionBlock(exhibition_id=exhibition.id, position=position, type=block.type)
        if isinstance(block, ArtworkBlockInput):
            number += 1
            row.artwork_id = block.artwork_id
            owned[block.artwork_id].position = number
        elif isinstance(block, TextBlockInput):
            row.text_style, row.content, row.align = block.style, block.content, block.align
        else:
            row.divider_style = block.style
        db.add(row)
    exhibition.updated_at = datetime.now(UTC)
    db.commit()
    return to_response(db, exhibition)
