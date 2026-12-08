from datetime import UTC, datetime, timedelta

import pytest

from search.models import SearchHistory
from tests.test_artworks import add_artwork
from tests.test_exhibitions import BASE, new_exhibition, published
from tests.test_users import ME, create_user

API = "/api/v1"
SEARCH = f"{API}/search"


def search(client, q, headers=None, **params):
    res = client.get(SEARCH, params={"q": q} | params, headers=headers or {})
    assert res.status_code == 200, res.json()
    return res.json()


def titles(section) -> list:
    return [e["title"] for e in section["items"]]


def make(client, headers, title, *, subtitle=None, description=None, tags=(), **settings):
    exhibition = published(client, headers, **settings)
    body = {"title": title} | ({"subtitle": subtitle} if subtitle else {}) | (
        {"description": description} if description else {}
    )
    client.patch(f"{BASE}/{exhibition['id']}", headers=headers, json=body)
    # published()가 넣는 기본 작품("바다의 오후")이 검색에 걸리지 않게 이름을 바꾼다.
    first = client.get(f"{BASE}/{exhibition['id']}/artworks", headers=headers).json()["items"][0]
    client.patch(f"{API}/artworks/{first['id']}", headers=headers, json={"title": f"{title} 대표작"})
    if tags:
        add_artwork(client, headers, exhibition["id"], title=f"{title} 작품", tags=list(tags))
    return exhibition


@pytest.fixture
def world(client):
    haneul, h = create_user(client, "haneul")
    client.patch(ME, headers=h, json={"nickname": "하늘"})
    jiwoo, j = create_user(client, "jiwoo")
    sea = make(client, h, "여름 바다", tags=["바다", "여름"])
    city = make(client, j, "도시의 빛", description="밤의 여름 거리", tags=["도시"])
    film = make(client, j, "필름 일기", subtitle="필름카메라로 담은 일상", tags=["필름", "바다"])
    make(client, h, "비밀 여름", visibility="private", tags=["바다"])  # 검색에 나오면 안 됨
    draft_id = new_exhibition(client, h)
    client.patch(f"{BASE}/{draft_id}", headers=h, json={"title": "여름 임시"})
    return {"haneul": (haneul, h), "jiwoo": (jiwoo, j), "sea": sea, "city": city, "film": film}


def test_search_exhibitions_by_text(client, world):
    body = search(client, "여름")
    # 제목, 소개에서 찾고, 공개 전시만
    assert sorted(titles(body["exhibitions"])) == ["도시의 빛", "여름 바다"]
    assert body["exhibitions"]["total"] == 2
    assert titles(search(client, "필름카메라")["exhibitions"]) == ["필름 일기"]  # 부제
    assert titles(search(client, "도시의 빛 작품")["exhibitions"]) == ["도시의 빛"]  # 작품 제목
    # 작가 이름(닉네임·아이디)으로도
    assert titles(search(client, "하늘")["exhibitions"]) == ["여름 바다"]
    assert sorted(titles(search(client, "jiwoo")["exhibitions"])) == ["도시의 빛", "필름 일기"]


def test_search_by_tag(client, world):
    # 한 단어면 태그로도 찾는다.
    assert sorted(titles(search(client, "바다")["exhibitions"])) == ["여름 바다", "필름 일기"]
    # #으로 시작하면 태그로만
    body = search(client, "#필름")
    assert body["query"] == "#필름"
    assert titles(body["exhibitions"]) == ["필름 일기"]
    assert body["artists"] == {"total": 0, "items": []}
    assert titles(search(client, "#여름")["exhibitions"]) == ["여름 바다"]  # 소개글의 '여름'은 태그가 아님


def test_tags_section(client, world):
    tags = search(client, "바다")["tags"]
    # 공개 전시에 쓰인 수 (비공개 전시는 세지 않음)
    assert tags == {"total": 1, "items": [{"name": "바다", "exhibition_count": 2}]}
    assert [t["name"] for t in search(client, "#여")["tags"]["items"]] == ["여름"]


def test_search_artists(client, world):
    haneul, _ = world["haneul"]
    artists = search(client, "하늘")["artists"]
    assert artists["total"] == 1
    assert (artists["items"][0]["id"], artists["items"][0]["nickname"]) == (haneul["id"], "하늘")
    # 아이디가 똑같은 사람이 먼저
    create_user(client, "jiwoo_fan")
    res = client.get(f"{SEARCH}/artists", params={"q": "jiwoo"}).json()
    assert [a["username"] for a in res["items"]] == ["jiwoo", "jiwoo_fan"]


def test_like_wildcards_are_literal(client, world):
    assert search(client, "%")["exhibitions"]["total"] == 0
    # _는 '아무 글자'가 아니라 밑줄 그대로 찾는다.
    assert search(client, "_")["artists"]["total"] == 0
    create_user(client, "a_b_c")
    assert [a["username"] for a in search(client, "_b_")["artists"]["items"]] == ["a_b_c"]


def test_more_results(client, world):
    res = client.get(f"{SEARCH}/exhibitions", params={"q": "바다", "limit": 1, "offset": 1}).json()
    assert res["total"] == 2 and len(res["items"]) == 1
    assert client.get(f"{SEARCH}/exhibitions", params={"q": "#도시"}).json()["total"] == 1


@pytest.mark.parametrize("q", ["", "   ", "#", "가" * 51])
def test_invalid_query(client, q):
    res = client.get(SEARCH, params={"q": q})
    assert res.status_code == 422


def test_hidden_like_count_in_results(client):
    _, author = create_user(client, "author")
    _, viewer = create_user(client, "viewer")
    exhibition = make(client, author, "여름 바다", show_like_count=False)
    client.put(f"{BASE}/{exhibition['id']}/like", headers=viewer)
    assert search(client, "여름", viewer)["exhibitions"]["items"][0]["like_count"] is None
    assert search(client, "여름", author)["exhibitions"]["items"][0]["like_count"] == 1


# ---------- 최근 검색어 ----------


def test_recent_searches(client):
    _, headers = create_user(client, "searcher")
    for q in ["여름 전시", "  사진   전시 ", "필름카메라", "여름 전시", "#바다"]:
        search(client, q, headers)
    recent = client.get(f"{SEARCH}/recent", headers=headers).json()["items"]
    assert recent == ["#바다", "여름 전시", "필름카메라", "사진 전시"]

    # × 하나 지우기
    assert client.delete(f"{SEARCH}/recent", headers=headers, params={"q": "필름카메라"}).status_code == 204
    assert client.get(f"{SEARCH}/recent", headers=headers).json()["items"] == ["#바다", "여름 전시", "사진 전시"]
    # 전부 지우기
    client.delete(f"{SEARCH}/recent", headers=headers)
    assert client.get(f"{SEARCH}/recent", headers=headers).json()["items"] == []

    # 로그인 안 하면 저장하지 않고, 최근 검색어 API는 로그인 필요
    search(client, "익명")
    assert client.get(f"{SEARCH}/recent").status_code == 401


def test_recent_keeps_10(client):
    _, headers = create_user(client, "searcher")
    for i in range(13):
        search(client, f"검색{i}", headers)
    recent = client.get(f"{SEARCH}/recent", headers=headers).json()["items"]
    assert recent == [f"검색{i}" for i in range(12, 2, -1)]


# ---------- 추천 검색어 ----------


def test_suggestions(client, db, world):
    people = [create_user(client, f"user{i}")[1] for i in range(3)]
    for h in people:
        search(client, "여름 전시", h)
    for h in people[:2]:
        search(client, "사진 전시", h)
    search(client, "내 비밀 검색어", people[0])  # 한 사람만 → 추천 안 됨

    items = client.get(f"{SEARCH}/suggestions").json()["items"]
    # 여러 사람이 검색한 말 → 인기 태그로 채움 (최대 5개)
    assert items[:2] == ["여름 전시", "사진 전시"]
    assert "내 비밀 검색어" not in items
    assert len(items) == 5 and set(items[2:]) <= {"바다", "여름", "도시", "필름"}
    assert items[2] == "바다"  # 공개 전시 2곳에 쓰인 태그

    # 7일이 지난 검색은 빠진다.
    for row in db.query(SearchHistory):
        row.searched_at = datetime.now(UTC) - timedelta(days=8)
    db.commit()
    assert client.get(f"{SEARCH}/suggestions").json()["items"][0] == "바다"


def test_suggestions_empty(client):
    assert client.get(f"{SEARCH}/suggestions").json() == {"items": []}
