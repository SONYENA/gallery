import pytest

from guestbook.models import GuestbookEntry
from tests.test_exhibitions import BASE, new_exhibition, people, published  # noqa: F401
from tests.test_users import create_user

GUESTBOOK = "/api/v1/guestbook"


def write(client, headers, exhibition_id, content="멋진 전시 감사합니다!", **params):
    return client.post(
        f"{BASE}/{exhibition_id}/guestbook", headers=headers, json={"content": content}, params=params
    )


def entries(client, headers, exhibition_id, **params) -> dict:
    res = client.get(f"{BASE}/{exhibition_id}/guestbook", headers=headers, params=params)
    assert res.status_code == 200, res.json()
    return res.json()


@pytest.fixture
def setup(client):
    author, author_headers = create_user(client, "author")
    visitor, visitor_headers = create_user(client, "visitor")
    exhibition = published(client, author_headers)
    return exhibition, author_headers, visitor, visitor_headers


def test_write_and_list(client, setup):
    exhibition, author_headers, visitor, visitor_headers = setup
    res = write(client, visitor_headers, exhibition["id"], content="  필름 특유의 색감이\n너무 좋아요.  ")
    assert res.status_code == 201
    body = res.json()
    assert body["content"] == "필름 특유의 색감이\n너무 좋아요."
    assert body["author"]["id"] == visitor["id"] and body["author"]["nickname"] == "visitor"
    assert (body["like_count"], body["is_liked"], body["can_delete"]) == (0, False, True)

    write(client, author_headers, exhibition["id"], content="와주셔서 감사해요")
    listing = entries(client, {}, exhibition["id"])
    assert listing["total"] == 2
    assert [e["content"] for e in listing["items"]] == ["와주셔서 감사해요", "필름 특유의 색감이\n너무 좋아요."]
    assert not any(e["can_delete"] for e in listing["items"])  # 로그인 안 함

    # 10-3 미리보기와 개수
    preview = entries(client, {}, exhibition["id"], limit=1)
    assert preview["total"] == 2 and len(preview["items"]) == 1
    assert client.get(f"{BASE}/{exhibition['id']}").json()["stats"]["guestbook_count"] == 2


@pytest.mark.parametrize("content", ["", "   ", "가" * 301, "제어\x00문자"])
def test_invalid_content(client, setup, content):
    exhibition, _, _, visitor_headers = setup
    res = write(client, visitor_headers, exhibition["id"], content=content)
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["content"]


def test_write_rules(client, setup):
    exhibition, author_headers, _, visitor_headers = setup
    assert write(client, {}, exhibition["id"]).status_code == 401
    assert write(client, visitor_headers, 999).status_code == 404

    draft_id = new_exhibition(client, author_headers)
    res = write(client, author_headers, draft_id)
    assert res.status_code == 422 and res.json()["code"] == "NOT_PUBLISHED"


def test_guestbook_disabled(client, setup):
    exhibition, author_headers, _, visitor_headers = setup
    entry = write(client, visitor_headers, exhibition["id"]).json()
    client.patch(f"{BASE}/{exhibition['id']}/settings", headers=author_headers, json={"allow_guestbook": False})

    res = write(client, visitor_headers, exhibition["id"])
    assert res.status_code == 422 and res.json()["code"] == "GUESTBOOK_DISABLED"
    # 다른 사람에게는 숨기고, 작가는 기존 글을 볼 수 있다.
    assert entries(client, visitor_headers, exhibition["id"]) == {"total": 0, "items": []}
    assert client.get(f"{BASE}/{exhibition['id']}", headers=visitor_headers).json()["stats"]["guestbook_count"] == 0
    assert entries(client, author_headers, exhibition["id"])["total"] == 1
    assert client.put(f"{GUESTBOOK}/{entry['id']}/like", headers=visitor_headers).status_code == 404
    # 내 글은 지울 수 있다.
    assert client.delete(f"{GUESTBOOK}/{entry['id']}", headers=visitor_headers).status_code == 204


def test_delete(client, setup):
    exhibition, author_headers, _, visitor_headers = setup
    _, stranger_headers = create_user(client, "stranger")
    mine = write(client, visitor_headers, exhibition["id"]).json()
    other = write(client, stranger_headers, exhibition["id"]).json()

    # 남의 글은 못 지운다.
    assert client.delete(f"{GUESTBOOK}/{other['id']}", headers=visitor_headers).status_code == 404
    assert client.delete(f"{GUESTBOOK}/{mine['id']}").status_code == 401
    # 글쓴이, 전시 작가는 지울 수 있다.
    author_view = entries(client, author_headers, exhibition["id"])["items"]
    assert all(e["can_delete"] for e in author_view)
    assert client.delete(f"{GUESTBOOK}/{mine['id']}", headers=visitor_headers).status_code == 204
    assert client.delete(f"{GUESTBOOK}/{other['id']}", headers=author_headers).status_code == 204
    assert client.delete(f"{GUESTBOOK}/{other['id']}", headers=author_headers).status_code == 404
    assert entries(client, author_headers, exhibition["id"])["total"] == 0


def test_edit(client, setup):
    exhibition, author_headers, _, visitor_headers = setup
    mine = write(client, visitor_headers, exhibition["id"]).json()
    assert mine["can_edit"] is True and mine["edited_at"] is None

    # 전시 작가도 남의 글은 못 고친다 (지우는 것만 가능).
    assert entries(client, author_headers, exhibition["id"])["items"][0]["can_edit"] is False
    res = client.patch(f"{GUESTBOOK}/{mine['id']}", headers=author_headers, json={"content": "바꿈"})
    assert res.status_code == 404
    assert client.patch(f"{GUESTBOOK}/{mine['id']}", json={"content": "바꿈"}).status_code == 401
    res = client.patch(f"{GUESTBOOK}/{mine['id']}", headers=visitor_headers, json={"content": "   "})
    assert res.status_code == 422

    res = client.patch(f"{GUESTBOOK}/{mine['id']}", headers=visitor_headers, json={"content": " 다시 써 봤어요 "})
    assert res.status_code == 200, res.json()
    assert res.json()["content"] == "다시 써 봤어요" and res.json()["edited_at"] is not None
    assert entries(client, visitor_headers, exhibition["id"])["items"][0]["content"] == "다시 써 봤어요"
    assert client.patch(f"{GUESTBOOK}/999999", headers=visitor_headers, json={"content": "x"}).status_code == 404


def test_like_and_sort(client, setup):
    exhibition, author_headers, _, visitor_headers = setup
    first = write(client, visitor_headers, exhibition["id"], content="첫 번째").json()
    second = write(client, visitor_headers, exhibition["id"], content="두 번째").json()
    third = write(client, visitor_headers, exhibition["id"], content="세 번째").json()

    url = f"{GUESTBOOK}/{first['id']}/like"
    assert client.put(url, headers=visitor_headers).json() == {"is_liked": True, "like_count": 1}
    assert client.put(url, headers=visitor_headers).json() == {"is_liked": True, "like_count": 1}
    client.put(url, headers=author_headers)
    client.put(f"{GUESTBOOK}/{second['id']}/like", headers=author_headers)

    by_likes = entries(client, visitor_headers, exhibition["id"], sort="likes")["items"]
    assert [e["id"] for e in by_likes] == [first["id"], second["id"], third["id"]]
    assert [(e["like_count"], e["is_liked"]) for e in by_likes] == [(2, True), (1, False), (0, False)]
    latest = entries(client, visitor_headers, exhibition["id"])["items"]
    assert [e["id"] for e in latest] == [third["id"], second["id"], first["id"]]

    assert client.delete(url, headers=visitor_headers).json() == {"is_liked": False, "like_count": 1}
    assert client.put(f"{GUESTBOOK}/999/like", headers=visitor_headers).status_code == 404


def test_hidden_like_count(client, setup):
    exhibition, author_headers, _, visitor_headers = setup
    client.patch(f"{BASE}/{exhibition['id']}/settings", headers=author_headers, json={"show_like_count": False})
    entry = write(client, visitor_headers, exhibition["id"]).json()
    assert entry["like_count"] is None
    assert client.put(f"{GUESTBOOK}/{entry['id']}/like", headers=visitor_headers).json()["like_count"] is None
    assert entries(client, author_headers, exhibition["id"])["items"][0]["like_count"] == 1


def test_visibility(client, people):  # noqa: F811
    exhibition = published(client, people["author"], visibility="followers")
    write(client, people["follower"], exhibition["id"])
    assert write(client, people["stranger"], exhibition["id"]).status_code == 404
    assert client.get(f"{BASE}/{exhibition['id']}/guestbook", headers=people["stranger"]).status_code == 404
    assert entries(client, people["follower"], exhibition["id"])["total"] == 1


def test_link_exhibition_needs_share_slug(client):
    _, author_headers = create_user(client, "author")
    _, visitor_headers = create_user(client, "visitor")
    exhibition = published(client, author_headers, visibility="link")
    assert write(client, visitor_headers, exhibition["id"]).status_code == 404
    slug = {"share_slug": exhibition["share_slug"]}
    entry = write(client, visitor_headers, exhibition["id"], **slug).json()
    assert entries(client, {}, exhibition["id"], **slug)["total"] == 1
    res = client.put(f"{GUESTBOOK}/{entry['id']}/like", headers=visitor_headers, params=slug)
    assert res.json()["is_liked"] is True


def test_deleting_exhibition_deletes_guestbook(client, setup, db):
    exhibition, author_headers, _, visitor_headers = setup
    entry = write(client, visitor_headers, exhibition["id"]).json()
    client.put(f"{GUESTBOOK}/{entry['id']}/like", headers=author_headers)
    client.delete(f"{BASE}/{exhibition['id']}", headers=author_headers)
    assert db.query(GuestbookEntry).count() == 0
