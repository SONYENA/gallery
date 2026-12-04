from sqlalchemy import select
from sqlalchemy.orm import Session

from artworks.models import Artwork, Tag, artwork_tags


def tags_by_exhibitions(db: Session, exhibition_ids: list[int]) -> dict[int, list[str]]:
    """전시별 작품 태그 (중복 없이, 많이 쓰인 순서는 따지지 않음)."""
    if not exhibition_ids:
        return {}
    rows = db.execute(
        select(Artwork.exhibition_id, Tag.name)
        .join(artwork_tags, artwork_tags.c.artwork_id == Artwork.id)
        .join(Tag, Tag.id == artwork_tags.c.tag_id)
        .where(Artwork.exhibition_id.in_(exhibition_ids))
        .order_by(Artwork.exhibition_id, Artwork.position, artwork_tags.c.position)
    )
    result: dict[int, list[str]] = {}
    for exhibition_id, name in rows:
        names = result.setdefault(exhibition_id, [])
        if name not in names:
            names.append(name)
    return result
