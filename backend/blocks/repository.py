from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from blocks.models import ExhibitionBlock


def list_by_exhibition(db: Session, exhibition_id: int) -> list[ExhibitionBlock]:
    return list(
        db.scalars(
            select(ExhibitionBlock)
            .where(ExhibitionBlock.exhibition_id == exhibition_id)
            .order_by(ExhibitionBlock.position, ExhibitionBlock.id)
        )
    )


def append_artwork(db: Session, exhibition_id: int, artwork_id: int) -> None:
    """작품을 추가하면 전시 구성 맨 뒤에 작품 블록을 붙인다."""
    current = db.scalar(
        select(func.max(ExhibitionBlock.position)).where(ExhibitionBlock.exhibition_id == exhibition_id)
    )
    db.add(
        ExhibitionBlock(
            exhibition_id=exhibition_id, position=(current or 0) + 1, type="artwork", artwork_id=artwork_id
        )
    )


def delete_all(db: Session, exhibition_id: int) -> None:
    db.execute(delete(ExhibitionBlock).where(ExhibitionBlock.exhibition_id == exhibition_id))
