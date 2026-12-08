import json

import httpx
import pytest

from core.config import get_settings
from main import app
from recommendations import service
from recommendations.service import get_http_client
from tests.test_exhibitions import BASE, published
from tests.test_users import create_user

URL = "/api/v1/recommendations"


@pytest.fixture(autouse=True)
def reset_rate_limit():
    service._calls.clear()
    yield
    service._calls.clear()


@pytest.fixture
def ai(monkeypatch):
    """가짜 Gemini. reply에 넣은 답을 돌려주고, 받은 요청을 requests에 남긴다."""
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "")
    get_settings.cache_clear()
    # status: 모든 모델의 응답 코드. statuses: 모델 이름별 응답 코드 ("timeout"이면 시간 초과)
    state = {"reply": None, "status": 200, "statuses": {}, "requests": []}

    def handler(request: httpx.Request) -> httpx.Response:
        state["requests"].append(request)
        model = request.url.path.rsplit("/", 1)[-1].split(":")[0]
        status = state["statuses"].get(model, state["status"])
        if status == "timeout":
            raise httpx.ReadTimeout("timed out", request=request)
        if status != 200:
            return httpx.Response(status, json={"error": "boom"})
        content = state["reply"] if isinstance(state["reply"], str) else json.dumps(state["reply"])
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": content}]}}]})

    app.dependency_overrides[get_http_client] = lambda: httpx.Client(transport=httpx.MockTransport(handler))
    yield state
    app.dependency_overrides.pop(get_http_client, None)
    get_settings.cache_clear()


@pytest.fixture
def no_ai(monkeypatch):
    # 빈 값으로 둬야 .env의 진짜 키를 읽지 않는다.
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def make(client, headers, title, *, description=None, subtitle=None, **settings):
    exhibition = published(client, headers, **settings)
    body = {"title": title} | ({"description": description} if description else {}) | (
        {"subtitle": subtitle} if subtitle else {}
    )
    client.patch(f"{BASE}/{exhibition['id']}", headers=headers, json=body)
    return exhibition


@pytest.fixture
def world(client):
    _, author = create_user(client, "author")
    _, viewer = create_user(client, "viewer")
    sea = make(client, author, "여름 바다", subtitle="여름의 바다와 일상을 담은 사진 전시")
    film = make(client, author, "필름으로 본 풍경", description="필름에 담은 따뜻한 일상의 풍경. 두 번째 문장.")
    city = make(client, author, "도시의 밤")
    hidden = make(client, author, "비밀 바다", visibility="private")
    return {"viewer": viewer, "author": author, "sea": sea, "film": film, "city": city, "hidden": hidden}


def ask(client, headers, **body):
    return client.post(URL, headers=headers, json=body)


# ---------- Gemini ----------


def test_ai_recommendation(client, world, ai):
    ai["reply"] = {
        "recommendations": [
            {"id": world["film"]["id"], "reason": "  따뜻한 일상을\n담은 필름 전시예요.  "},
            {"id": world["sea"]["id"], "reason": "여름 바다를 좋아하신다면 딱이에요."},
        ]
    }
    res = ask(client, world["viewer"], query="여름 바다, 따뜻한 감성", moods=["warm", "vintage"])
    assert res.status_code == 200, res.json()
    body = res.json()
    assert body["source"] == "ai"
    assert [r["exhibition"]["id"] for r in body["items"]] == [world["film"]["id"], world["sea"]["id"]]
    assert body["items"][0]["reason"] == "따뜻한 일상을 담은 필름 전시예요."
    assert body["items"][0]["exhibition"]["title"] == "필름으로 본 풍경"
    assert body["items"][0]["exhibition"]["like_count"] == 0

    # Gemini에 보낸 내용: 요청, 분위기 이름, 공개 전시 후보만
    [request] = ai["requests"]
    assert request.url.path.endswith("/models/test-model:generateContent")
    assert request.headers["x-goog-api-key"] == "gm-test" and "key=" not in str(request.url)
    sent = json.loads(request.content)
    assert sent["generationConfig"] == {"responseMimeType": "application/json"}
    assert "큐레이터" in sent["systemInstruction"]["parts"][0]["text"]
    payload = json.loads(sent["contents"][0]["parts"][0]["text"])
    assert payload["request"] == "여름 바다, 따뜻한 감성" and payload["moods"] == ["따뜻한", "빈티지한"]
    ids = {c["id"] for c in payload["candidates"]}
    assert ids == {world["sea"]["id"], world["film"]["id"], world["city"]["id"]}
    sea = next(c for c in payload["candidates"] if c["id"] == world["sea"]["id"])
    assert sea["category"] == "여행" and sea["subtitle"] == "여름의 바다와 일상을 담은 사진 전시"


def test_ai_answer_is_checked(client, world, ai):
    ai["reply"] = {
        "recommendations": [
            {"id": world["hidden"]["id"], "reason": "비공개 전시"},  # 후보가 아님
            {"id": 999, "reason": "지어낸 전시"},
            {"id": world["city"]["id"], "reason": "가" * 200},  # 너무 긴 이유는 자름
            {"id": world["city"]["id"], "reason": "중복"},
            {"id": str(world["sea"]["id"]), "reason": "id가 글자"},
            {"id": world["film"]["id"], "reason": ""},
            "잘못된 항목",
        ]
    }
    body = ask(client, world["viewer"], query="밤").json()
    assert body["source"] == "ai"
    assert [r["exhibition"]["id"] for r in body["items"]] == [world["city"]["id"]]
    assert len(body["items"][0]["reason"]) == 80 and body["items"][0]["reason"].endswith("…")


@pytest.mark.parametrize("reply", ["이건 JSON이 아니에요", {"wrong": []}, {"recommendations": []}])
def test_bad_ai_answer_falls_back(client, world, ai, reply):
    ai["reply"] = reply
    body = ask(client, world["viewer"], query="여름 바다").json()
    assert body["source"] == "keyword"
    assert body["items"][0]["exhibition"]["id"] == world["sea"]["id"]


def test_ai_error_falls_back(client, world, ai):
    ai["status"] = 500
    body = ask(client, world["viewer"], query="필름").json()
    assert body["source"] == "keyword" and body["items"][0]["exhibition"]["id"] == world["film"]["id"]


def _models(ai) -> list[str]:
    return [r.url.path.rsplit("/", 1)[-1].split(":")[0] for r in ai["requests"]]


@pytest.mark.parametrize("first", [503, 429, "timeout"])
def test_busy_model_retries_with_fallback(client, world, ai, monkeypatch, first):
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "spare-model")
    get_settings.cache_clear()
    ai["statuses"] = {"test-model": first}
    ai["reply"] = {"recommendations": [{"id": world["city"]["id"], "reason": "도시의 밤이에요."}]}
    body = ask(client, world["viewer"], query="도시").json()
    assert body["source"] == "ai" and body["items"][0]["exhibition"]["id"] == world["city"]["id"]
    assert _models(ai) == ["test-model", "spare-model"]


def test_both_models_busy_falls_back(client, world, ai, monkeypatch):
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "spare-model")
    get_settings.cache_clear()
    ai["status"] = 503
    body = ask(client, world["viewer"], query="필름").json()
    assert body["source"] == "keyword"
    assert _models(ai) == ["test-model", "spare-model"]


def test_key_error_does_not_retry(client, world, ai, monkeypatch):
    # 키가 틀린 것(4xx)은 다른 모델로 해도 같아서 바로 단어 매칭
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "spare-model")
    get_settings.cache_clear()
    ai["status"] = 403
    assert ask(client, world["viewer"], query="필름").json()["source"] == "keyword"
    assert _models(ai) == ["test-model"]


def test_no_fallback_model_tries_once(client, world, ai):
    ai["status"] = 503
    assert ask(client, world["viewer"], query="필름").json()["source"] == "keyword"
    assert _models(ai) == ["test-model"]


def test_exclude_for_retry(client, world, ai):
    ai["reply"] = {"recommendations": [{"id": world["city"]["id"], "reason": "도시의 밤이에요."}]}
    ask(client, world["viewer"], query="여름", exclude_ids=[world["sea"]["id"], world["film"]["id"]])
    payload = json.loads(json.loads(ai["requests"][0].content)["contents"][0]["parts"][0]["text"])
    assert {c["id"] for c in payload["candidates"]} == {world["city"]["id"]}


# ---------- AI 없이 ----------


def test_keyword_fallback_without_key(client, world, no_ai):
    body = ask(client, world["viewer"], query="여름 바다").json()
    assert body["source"] == "keyword"
    first = body["items"][0]
    assert first["exhibition"]["id"] == world["sea"]["id"]
    assert first["reason"] == "여름의 바다와 일상을 담은 사진 전시"  # 부제
    assert len(body["items"]) == 3  # 맞는 게 적으면 인기 전시로 채움

    # 분위기만 골라도 된다 (warm → '따뜻'이 소개에 있는 전시)
    body = ask(client, world["viewer"], moods=["warm"]).json()
    assert body["items"][0]["exhibition"]["id"] == world["film"]["id"]
    assert body["items"][0]["reason"] == "필름에 담은 따뜻한 일상의 풍경."  # 소개 첫 문장


def test_no_public_exhibitions(client, no_ai):
    _, headers = create_user(client, "viewer")
    assert ask(client, headers, query="여름").json() == {"source": "keyword", "items": []}


# ---------- 입력·권한·횟수 ----------


@pytest.mark.parametrize(
    "body",
    [{}, {"query": "   "}, {"query": "가" * 101}, {"moods": ["sad"]}, {"query": "a", "exclude_ids": list(range(31))}],
)
def test_invalid_request(client, body, no_ai):
    _, headers = create_user(client, "viewer")
    assert client.post(URL, headers=headers, json=body).status_code == 422


def test_login_required(client):
    assert client.post(URL, json={"query": "여름"}).status_code == 401


def test_rate_limit(client, world, no_ai):
    for _ in range(5):
        assert ask(client, world["viewer"], query="여름").status_code == 200
    res = ask(client, world["viewer"], query="여름")
    assert res.status_code == 429 and res.json()["code"] == "TOO_MANY_REQUESTS"
    assert ask(client, world["author"], query="여름").status_code == 200  # 사람마다 따로
