from sqlalchemy import delete, func, insert, select
from sqlalchemy.orm import Session

from artworks.models import Artwork, Tag, artwork_tags
from exhibitions.models import Exhibition


def get(db: Session, artwork_id: int) -> Artwork | None:
    return db.get(Artwork, artwork_id)


def list_by_exhibition(db: Session, exhibition_id: int) -> list[Artwork]:
    return list(
        db.scalars(
            select(Artwork)
            .where(Artwork.exhibition_id == exhibition_id)
            .order_by(Artwork.position, Artwork.id)
        )
    )


def count_by_exhibition(db: Session, exhibition_id: int) -> int:
    return db.scalar(select(func.count()).where(Artwork.exhibition_id == exhibition_id))


def counts_by_exhibitions(db: Session, exhibition_ids: list[int]) -> dict[int, int]:
    if not exhibition_ids:
        return {}
    rows = db.execute(
        select(Artwork.exhibition_id, func.count())
        .where(Artwork.exhibition_id.in_(exhibition_ids))
        .group_by(Artwork.exhibition_id)
    )
    return {exhibition_id: count for exhibition_id, count in rows}


def count_owned(db: Session, owner_id: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Artwork)
        .join(Exhibition, Artwork.exhibition_id == Exhibition.id)
        .where(Exhibition.owner_id == owner_id)
    )


def next_position(db: Session, exhibition_id: int) -> int:
    current = db.scalar(
        select(func.max(Artwork.position)).where(Artwork.exhibition_id == exhibition_id)
    )
    return (current or 0) + 1


def list_owned(db: Session, owner_id: int, exclude_exhibition_id: int | None) -> list[tuple[Artwork, Exhibition]]:
    query = (
        select(Artwork, Exhibition)
        .join(Exhibition, Artwork.exhibition_id == Exhibition.id)
        .where(Exhibition.owner_id == owner_id)
    )
    if exclude_exhibition_id is not None:
        query = query.where(Artwork.exhibition_id != exclude_exhibition_id)
    query = query.order_by(Exhibition.updated_at.desc(), Exhibition.id.desc(), Artwork.position)
    return [(artwork, exhibition) for artwork, exhibition in db.execute(query)]


def list_owned_by_ids(db: Session, owner_id: int, artwork_ids: list[int]) -> list[Artwork]:
    return list(
        db.scalars(
            select(Artwork)
            .join(Exhibition, Artwork.exhibition_id == Exhibition.id)
            .where(Exhibition.owner_id == owner_id, Artwork.id.in_(artwork_ids))
        )
    )


def shift_positions_after(db: Session, exhibition_id: int, position: int) -> None:
    """작품을 지운 뒤 뒤쪽 번호를 하나씩 당긴다."""
    for artwork in db.scalars(
        select(Artwork)
        .where(Artwork.exhibition_id == exhibition_id, Artwork.position > position)
        .order_by(Artwork.position)
    ):
        artwork.position -= 1


def set_tags(db: Session, artwork: Artwork, names: list[str]) -> None:
    """태그를 입력한 순서대로 저장한다. 없는 태그는 새로 만든다."""
    existing = {tag.name: tag for tag in db.scalars(select(Tag).where(Tag.name.in_(names)))}
    for name in names:
        if name not in existing:
            tag = Tag(name=name)
            db.add(tag)
            existing[name] = tag
    db.flush()
    db.execute(delete(artwork_tags).where(artwork_tags.c.artwork_id == artwork.id))
    if names:
        db.execute(
            insert(artwork_tags),
            [
                {"artwork_id": artwork.id, "tag_id": existing[name].id, "position": i}
                for i, name in enumerate(names)
            ],
        )
    db.expire(artwork, ["tags"])
