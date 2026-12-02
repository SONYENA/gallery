import logging
from functools import lru_cache

import httpx
from fastapi import status

from core.config import get_settings
from core.exceptions import AppError
from places.schemas import PlaceResponse

logger = logging.getLogger(__name__)

KAKAO_KEYWORD_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
# 카카오 키워드 검색은 한 번에 최대 15개까지 돌려준다.
MAX_RESULTS = 15


@lru_cache
def get_http_client() -> httpx.Client:
    # 연결을 재사용하도록 하나만 만들어 둔다. 테스트에서는 가짜 클라이언트로 바꾼다.
    return httpx.Client(timeout=5.0)


def _coordinate(value: str | None) -> float | None:
    # 좌표는 WGS84 소수 문자열로 온다. (x = 경도, y = 위도)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _failed() -> AppError:
    return AppError(
        status.HTTP_502_BAD_GATEWAY,
        "PLACE_SEARCH_FAILED",
        "장소 검색에 실패했습니다. 잠시 후 다시 시도해 주세요.",
    )


def search(client: httpx.Client, query: str) -> list[PlaceResponse]:
    api_key = get_settings().kakao_rest_api_key
    if not api_key:
        raise AppError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "PLACE_SEARCH_UNAVAILABLE",
            "장소 검색을 사용할 수 없습니다.",
        )

    try:
        res = client.get(
            KAKAO_KEYWORD_SEARCH_URL,
            params={"query": query, "size": MAX_RESULTS},
            headers={"Authorization": f"KakaoAK {api_key.get_secret_value()}"},
        )
    except httpx.HTTPError as exc:
        logger.warning("카카오 장소 검색 연결 실패: %r", exc)
        raise _failed() from None

    if res.status_code != status.HTTP_200_OK:
        # 키 오류(401), 호출 한도 초과(429) 등. 원인은 서버 로그로만 남긴다.
        logger.warning("카카오 장소 검색 오류 %s: %s", res.status_code, res.text[:300])
        raise _failed()

    try:
        return [
            PlaceResponse(
                id=doc["id"],
                name=doc["place_name"],
                category=doc.get("category_name", ""),
                road_address=doc.get("road_address_name", ""),
                address=doc.get("address_name", ""),
                lat=_coordinate(doc.get("y")),
                lng=_coordinate(doc.get("x")),
                map_url=doc.get("place_url", ""),
            )
            for doc in res.json()["documents"]
        ]
    except (ValueError, KeyError, TypeError) as exc:
        logger.warning("카카오 장소 검색 응답 형식 오류: %r", exc)
        raise _failed() from None
