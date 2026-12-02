"""Jamendo API로 배경음악 후보를 찾고 받는다. 서비스 실행 중에는 쓰지 않고, 곡을 고를 때만 쓴다."""

import re
from dataclasses import dataclass

import httpx

from music.genres import Genre

API_URL = "https://api.jamendo.com/v3.0/tracks/"
MAX_AUDIO_BYTES = 50 * 1024 * 1024
# 상업적 이용과 편집이 가능한 라이선스만 허용한다. (NC: 비영리 전용, ND: 변경 금지 → 제외)
ALLOWED_LICENSES = {"by": "CC BY", "by-sa": "CC BY-SA"}
_LICENSE_URL = re.compile(r"creativecommons\.org/licenses/([a-z-]+)/([\d.]+)")


class JamendoError(Exception):
    pass


@dataclass
class JamendoTrack:
    jamendo_id: str
    title: str
    artist: str
    duration_seconds: int
    license_name: str
    license_url: str
    source_url: str
    download_url: str


def license_name(license_url: str) -> str | None:
    """허용하는 라이선스면 "CC BY 4.0" 같은 이름을, 아니면 None을 돌려준다."""
    match = _LICENSE_URL.search(license_url or "")
    if not match or match[1] not in ALLOWED_LICENSES:
        return None
    return f"{ALLOWED_LICENSES[match[1]]} {match[2]}"


def to_track(item: dict) -> tuple[JamendoTrack | None, str]:
    """(곡, 쓸 수 없는 이유)를 돌려준다. 쓸 수 있으면 이유는 빈 문자열이다."""
    name = license_name(item.get("license_ccurl", ""))
    if name is None:
        return None, f"허용하지 않는 라이선스 ({item.get('license_ccurl') or '없음'})"
    if not item.get("audiodownload_allowed") or not item.get("audiodownload"):
        return None, "다운로드가 허용되지 않은 곡"
    return (
        JamendoTrack(
            jamendo_id=str(item["id"]),
            title=item["name"],
            artist=item["artist_name"],
            duration_seconds=int(item["duration"]),
            license_name=name,
            license_url=item["license_ccurl"],
            source_url=item.get("shareurl") or f"https://www.jamendo.com/track/{item['id']}",
            download_url=item["audiodownload"],
        ),
        "",
    )


def _request(client: httpx.Client, client_id: str, params: dict) -> list[dict]:
    try:
        res = client.get(
            API_URL,
            params={"client_id": client_id, "format": "json", "audiodlformat": "mp32", **params},
        )
        res.raise_for_status()
        data = res.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise JamendoError(f"Jamendo API 호출 실패: {exc}") from exc
    if data.get("headers", {}).get("status") != "success":
        raise JamendoError(f"Jamendo API 오류: {data.get('headers', {}).get('error_message')}")
    return data["results"]


def search(client: httpx.Client, client_id: str, genre: Genre, limit: int = 30) -> list[dict]:
    return _request(
        client,
        client_id,
        {
            "fuzzytags": genre.jamendo_tags,
            "vocalinstrumental": "instrumental",
            "ccnc": "false",
            "ccnd": "false",
            "durationbetween": "60_420",
            "order": "popularity_total",
            "limit": limit,
        },
    )


def get(client: httpx.Client, client_id: str, jamendo_id: str) -> dict | None:
    results = _request(client, client_id, {"id": jamendo_id})
    return results[0] if results else None


def download(client: httpx.Client, url: str) -> bytes:
    try:
        with client.stream("GET", url) as res:
            res.raise_for_status()
            data = bytearray()
            for chunk in res.iter_bytes():
                data += chunk
                if len(data) > MAX_AUDIO_BYTES:
                    raise JamendoError("음원 파일이 너무 큽니다.")
            return bytes(data)
    except httpx.HTTPError as exc:
        raise JamendoError(f"음원 다운로드 실패: {exc}") from exc
