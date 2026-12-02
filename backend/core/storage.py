from functools import lru_cache
from pathlib import Path

from core.config import get_settings


class LocalStorage:
    """업로드 파일을 서버 디스크에 저장한다.

    배포할 때 S3 같은 외부 저장소로 바꾸려면 같은 메서드(save, exists, delete, url)를 가진
    클래스를 만들고 get_storage()에서 그것을 반환하면 된다.
    """

    def __init__(self, root: Path, base_url: str):
        self.root = root
        self.base_url = base_url.rstrip("/")

    def save(self, key: str, data: bytes) -> None:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def exists(self, key: str) -> bool:
        return (self.root / key).is_file()

    def delete(self, key: str) -> None:
        (self.root / key).unlink(missing_ok=True)

    def url(self, key: str) -> str:
        return f"{self.base_url}/{key}"


@lru_cache
def get_storage() -> LocalStorage:
    settings = get_settings()
    root = Path(settings.media_dir)
    root.mkdir(parents=True, exist_ok=True)
    return LocalStorage(root, settings.media_base_url)
