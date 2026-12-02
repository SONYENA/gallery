"""장르별로 쓸 수 있는 Jamendo 후보 곡을 보여준다. 마음에 드는 곡의 id를 catalog.json에 적는다.

사용법 (backend 폴더에서):
    python -m music.search calm
    python -m music.search calm --tags "piano calm"   # 다른 태그로 찾아보기

허용하지 않는 라이선스(NC, ND)와 다운로드가 막힌 곡은 빼고 보여준다.
"""

import argparse
import json
import sys

import httpx

from core.config import get_settings
from music import jamendo
from music.genres import GENRES_BY_CODE, Genre
from music.sync import CATALOG_PATH


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("genre", choices=list(GENRES_BY_CODE))
    parser.add_argument("--tags", help="genres.py의 태그 대신 쓸 Jamendo 태그")
    parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()

    client_id = get_settings().jamendo_client_id
    if not client_id:
        print(".env에 JAMENDO_CLIENT_ID를 넣어 주세요.")
        return 1

    genre = GENRES_BY_CODE[args.genre]
    if args.tags:
        genre = Genre(genre.code, genre.label, args.tags)
    chosen = set(map(str, json.loads(CATALOG_PATH.read_text(encoding="utf-8")).get(genre.code, [])))

    with httpx.Client(timeout=30.0) as client:
        try:
            items = jamendo.search(client, client_id, genre, args.limit)
        except jamendo.JamendoError as exc:
            print(exc)
            return 1

    print(f"[{genre.label}] 태그: {genre.jamendo_tags}")
    shown = 0
    for item in items:
        track, _ = jamendo.to_track(item)
        if track is None:
            continue
        shown += 1
        mark = "✓" if track.jamendo_id in chosen else " "
        minutes, seconds = divmod(track.duration_seconds, 60)
        print(
            f"{mark} {track.jamendo_id:>8}  {minutes:02d}:{seconds:02d}  "
            f"{track.license_name:<12} {track.title} - {track.artist}\n"
            f"             {track.source_url}"
        )
    print(f"쓸 수 있는 곡 {shown}개 (검색 결과 {len(items)}개 중)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
