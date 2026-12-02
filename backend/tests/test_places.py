import httpx
import pytest
from pydantic import SecretStr

from core.config import get_settings
from main import app
from places.service import get_http_client
from tests.test_users import create_user

SEARCH = "/api/v1/places/search"

KAKAO_RESPONSE = {
    "meta": {"total_count": 2, "pageable_count": 2, "is_end": True},
    "documents": [
        {
            "id": "8165297",
            "place_name": "갤러리 가나",
            "category_name": "문화,예술 > 문화시설 > 미술관",
            "road_address_name": "서울 종로구 삼일대로 27",
            "address_name": "서울 종로구 관훈동 1",
            "x": "126.985",
            "y": "37.57",
            "place_url": "http://place.map.kakao.com/8165297",
        },
        {
            "id": "100",
            "place_name": "가나아트센터",
            "category_name": "문화,예술 > 문화시설 > 미술관",
            "road_address_name": "",
            "address_name": "서울 종로구 평창동 97",
            "x": "",
            "y": "",
            "place_url": "http://place.map.kakao.com/100",
        },
    ],
}


@pytest.fixture
def kakao(monkeypatch):
    """카카오 API 대신 응답할 가짜 서버. 받은 요청을 기록한다."""
    monkeypatch.setattr(get_settings(), "kakao_rest_api_key", SecretStr("test-key"))
    state = {"requests": [], "response": httpx.Response(200, json=KAKAO_RESPONSE)}

    def handler(request: httpx.Request) -> httpx.Response:
        state["requests"].append(request)
        response = state["response"]
        if isinstance(response, Exception):
            raise response
        return response

    app.dependency_overrides[get_http_client] = lambda: httpx.Client(
        transport=httpx.MockTransport(handler)
    )
    yield state
    app.dependency_overrides.pop(get_http_client, None)


def test_search(client, kakao):
    _, headers = create_user(client)
    res = client.get(SEARCH, params={"q": " 갤러리 가나 "}, headers=headers)
    assert res.status_code == 200
    assert res.json()["items"] == [
        {
            "id": "8165297",
            "name": "갤러리 가나",
            "category": "문화,예술 > 문화시설 > 미술관",
            "road_address": "서울 종로구 삼일대로 27",
            "address": "서울 종로구 관훈동 1",
            "lat": 37.57,
            "lng": 126.985,
            "map_url": "http://place.map.kakao.com/8165297",
        },
        {
            "id": "100",
            "name": "가나아트센터",
            "category": "문화,예술 > 문화시설 > 미술관",
            "road_address": "",
            "address": "서울 종로구 평창동 97",
            "lat": None,
            "lng": None,
            "map_url": "http://place.map.kakao.com/100",
        },
    ]
    sent = kakao["requests"][0]
    assert str(sent.url).startswith("https://dapi.kakao.com/v2/local/search/keyword.json")
    assert sent.url.params["query"] == "갤러리 가나"
    assert sent.url.params["size"] == "15"
    assert sent.headers["Authorization"] == "KakaoAK test-key"


def test_no_results(client, kakao):
    _, headers = create_user(client)
    kakao["response"] = httpx.Response(200, json={"meta": {}, "documents": []})
    res = client.get(SEARCH, params={"q": "없는장소"}, headers=headers)
    assert res.json() == {"items": []}


def test_blank_query_does_not_call_kakao(client, kakao):
    _, headers = create_user(client)
    res = client.get(SEARCH, params={"q": "   "}, headers=headers)
    assert res.json() == {"items": []}
    assert kakao["requests"] == []


@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "가" * 101}])
def test_invalid_query(client, kakao, params):
    _, headers = create_user(client)
    res = client.get(SEARCH, params=params, headers=headers)
    assert res.status_code == 422
    assert res.json()["errors"][0]["field"] == "q"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"errorType": "AccessDeniedError"}),
        httpx.Response(429, json={"errorType": "RequestThrottled"}),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"unexpected": True}),
        httpx.ConnectTimeout("timeout"),
    ],
)
def test_kakao_failures(client, kakao, response):
    _, headers = create_user(client)
    kakao["response"] = response
    res = client.get(SEARCH, params={"q": "갤러리"}, headers=headers)
    assert res.status_code == 502
    assert res.json()["code"] == "PLACE_SEARCH_FAILED"
    # 카카오 키나 내부 오류 내용은 응답에 드러나지 않는다.
    assert "test-key" not in res.text and "errorType" not in res.text


def test_missing_key(client, kakao, monkeypatch):
    _, headers = create_user(client)
    monkeypatch.setattr(get_settings(), "kakao_rest_api_key", None)
    res = client.get(SEARCH, params={"q": "갤러리"}, headers=headers)
    assert res.status_code == 503
    assert res.json()["code"] == "PLACE_SEARCH_UNAVAILABLE"
    assert kakao["requests"] == []


def test_requires_login(client, kakao):
    assert client.get(SEARCH, params={"q": "갤러리"}).status_code == 401
    assert kakao["requests"] == []
