from sqlalchemy.orm import Session

from uploads.models import Image


def get_owned(db: Session, image_id: int, owner_id: int) -> Image | None:
    image = db.get(Image, image_id)
    return image if image is not None and image.owner_id == owner_id else None


def create(db: Session, image: Image) -> Image:
    db.add(image)
    db.commit()
    return image
