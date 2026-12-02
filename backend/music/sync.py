"""catalog.json에 적은 곡을 Jamendo에서 받아 DB에 넣는다.

사용법 (backend 폴더에서):
    python -m music.sync

- 새로 적은 곡은 음원을 받아 추가하고, 이미 있는 곡은 정보와 순서만 갱신한다.
- catalog.json에서 뺀 곡과, 라이선스가 바뀌어 쓸 수 없게 된 곡은 "사용 안 함"으로 바꾼다.
- 여러 번 실행해도 결과가 같다.
"""

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from core.config import get_settings
from core.storage import get_storage
from music import jamendo, repository
from music.genres import GENRES_BY_CODE
from music.models import MusicTrack

CATALOG_PATH = Path(__file__).with_name("catalog.json")


@dataclass
class SyncResult:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    deactivated: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def sync(
    db: Session,
    client: httpx.Client,
    client_id: str,
    catalog: dict[str, list[str]],
    log: Callable[[str], None] = print,
) -> SyncResult:
    unknown = set(catalog) - set(GENRES_BY_CODE)
    if unknown:
        raise ValueError(f"genres.py에 없는 장르: {', '.join(sorted(unknown))}")

    storage = get_storage()
    existing = {track.jamendo_id: track for track in repository.list_all(db)}
    kept: set[str] = set()
    result = SyncResult()

    for genre, ids in catalog.items():
        for order, jamendo_id in enumerate(map(str, ids)):
            # 네트워크 오류는 JamendoError로 전체를 멈춘다. (일시적 오류로 곡을 내리지 않도록)
            item = jamendo.get(client, client_id, jamendo_id)
            track, reason = jamendo.to_track(item) if item else (None, "Jamendo에 없는 곡")
            if track is None:
                result.skipped.append(jamendo_id)
                log(f"  건너뜀 {jamendo_id}: {reason}")
                continue

            key = f"music/{jamendo_id}.mp3"
            if not storage.exists(key):
                log(f"  다운로드 {jamendo_id}: {track.title} - {track.artist}")
                storage.save(key, jamendo.download(client, track.download_url))

            row = existing.get(jamendo_id)
            if row is None:
                row = MusicTrack(jamendo_id=jamendo_id)
                db.add(row)
                result.added.append(jamendo_id)
            else:
                result.updated.append(jamendo_id)
            row.genre = genre
            row.sort_order = order
            row.title = track.title
            row.artist = track.artist
            row.duration_seconds = track.duration_seconds
            row.storage_key = key
            row.license_name = track.license_name
            row.license_url = track.license_url
            row.source_url = track.source_url
            row.is_active = True
            kept.add(jamendo_id)

    for jamendo_id, row in existing.items():
        if jamendo_id not in kept and row.is_active:
            row.is_active = False
            result.deactivated.append(jamendo_id)
            log(f"  사용 안 함 {jamendo_id}: {row.title}")

    db.commit()
    return result


def main() -> int:
    from core.database import SessionLocal

    client_id = get_settings().jamendo_client_id
    if not client_id:
        print(".env에 JAMENDO_CLIENT_ID를 넣어 주세요.")
        return 1

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    with SessionLocal() as db, httpx.Client(timeout=30.0, follow_redirects=True) as client:
        try:
            result = sync(db, client, client_id, catalog)
        except jamendo.JamendoError as exc:
            print(f"중단: {exc}")
            return 1
    print(
        f"완료: 추가 {len(result.added)}, 갱신 {len(result.updated)}, "
        f"사용 안 함 {len(result.deactivated)}, 건너뜀 {len(result.skipped)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
