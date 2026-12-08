from datetime import date

from exhibitions.models import Exhibition
from tests.test_artworks import add_artwork
from tests.test_exhibitions import BASE, new_exhibition, published
from tests.test_users import ME, create_user

USERS = "/api/v1/users"


def author_list(client, headers, user_id, **params) -> dict:
    res = client.get(f"{USERS}/{user_id}/exhibitions", headers=headers, params=params)
    assert res.status_code == 200, res.json()
    return res.json()


def ids(body) -> list[int]:
    return [e["id"] for e in body["items"]]


def test_author_exhibitions_by_viewer(client, db):
    author, author_headers = create_user(client, "author")
    follower, follower_headers = create_user(client, "follower")
    _, stranger_headers = create_user(client, "stranger")
    client.put(f"{USERS}/{author['id']}/follow", headers=follower_headers)

    public = published(client, author_headers)
    followers = published(client, author_headers, visibility="followers")
    link = published(client, author_headers, visibility="link")
    private = published(client, author_headers, visibility="private")
    closed = published(client, author_headers)
    new_exhibition(client, author_headers)  # 임시저장
    row = db.get(Exhibition, closed["id"])
    row.end_date = date(2020, 1, 31)  # 기간이 끝나 자동 비공개
    db.commit()

    expected = {
        "anonymous": ({}, [public["id"]]),
        "stranger": (stranger_headers, [public["id"]]),
        "follower": (follower_headers, [followers["id"], public["id"]]),
        "author": (author_headers, [closed["id"], private["id"], link["id"], followers["id"], public["id"]]),
    }
    for who, (headers, want) in expected.items():
        body = author_list(client, headers, author["id"])
        assert ids(body) == want, who  # 최근 발행한 순서
        assert body["total"] == len(want), who
        profile = client.get(f"{USERS}/{author['id']}", headers=headers).json()
        assert profile["exhibition_count"] == len(want), who


def test_other_exhibitions_and_paging(client):
    author, headers = create_user(client, "author")
    first, second, third = (published(client, headers) for _ in range(3))

    other = author_list(client, {}, author["id"], exclude_exhibition_id=third["id"])
    assert ids(other) == [second["id"], first["id"]] and other["total"] == 2

    page = author_list(client, {}, author["id"], limit=1, offset=1)
    assert ids(page) == [second["id"]] and page["total"] == 3
    item = page["items"][0]
    assert item["title"] == "스물셋의 여름" and item["cover_image_url"] and item["like_count"] == 0

    assert client.get(f"{USERS}/999/exhibitions").status_code == 404
    assert client.get(f"{USERS}/{author['id']}/exhibitions", params={"limit": 0}).status_code == 422


def test_hidden_like_count_in_author_list(client):
    author, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers, show_like_count=False)
    client.put(f"{BASE}/{exhibition['id']}/like", headers=viewer_headers)
    assert author_list(client, viewer_headers, author["id"])["items"][0]["like_count"] is None
    assert author_list(client, author_headers, author["id"])["items"][0]["like_count"] == 1


def test_my_counts(client):
    _, headers = create_user(client, "author")
    exhibition = published(client, headers)  # 작품 1점
    draft_id = new_exhibition(client, headers)
    add_artwork(client, headers, draft_id)
    add_artwork(client, headers, draft_id)

    me = client.get(ME, headers=headers).json()
    assert (me["exhibition_count"], me["artwork_count"]) == (2, 3)

    items = {e["id"]: e for e in client.get("/api/v1/users/me/exhibitions", headers=headers).json()["items"]}
    assert items[exhibition["id"]]["artwork_count"] == 1
    assert items[draft_id]["artwork_count"] == 2
