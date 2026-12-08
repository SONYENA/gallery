from datetime import UTC, datetime, timedelta

from likes.models import ExhibitionView
from tests.test_exhibitions import BASE, new_exhibition, published
from tests.test_users import create_user

ARTWORKS = "/api/v1/artworks"


def first_artwork(client, headers, exhibition_id, **params) -> dict:
    res = client.get(f"{BASE}/{exhibition_id}/artworks", headers=headers, params=params)
    return res.json()["items"][0]


# ---------- 전시회 좋아요 ----------


def test_like_exhibition(client):
    author, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers)
    url = f"{BASE}/{exhibition['id']}/like"

    assert exhibition["stats"] == {"view_count": 0, "like_count": 0, "is_liked": False, "guestbook_count": 0, "live_viewer_count": 0}
    res = client.put(url, headers=viewer_headers)
    assert res.status_code == 200
    assert res.json() == {"is_liked": True, "like_count": 1}
    assert client.put(url, headers=viewer_headers).json() == {"is_liked": True, "like_count": 1}

    stats = client.get(f"{BASE}/{exhibition['id']}", headers=viewer_headers).json()["stats"]
    assert (stats["like_count"], stats["is_liked"]) == (1, True)
    mine = client.get("/api/v1/users/me/exhibitions", headers=author_headers).json()["items"][0]
    assert mine["like_count"] == 1

    assert client.delete(url, headers=viewer_headers).json() == {"is_liked": False, "like_count": 0}
    assert client.delete(url, headers=viewer_headers).status_code == 200


def test_like_requires_login_and_published(client):
    _, headers = create_user(client, "author")
    exhibition = published(client, headers)
    assert client.put(f"{BASE}/{exhibition['id']}/like").status_code == 401

    draft_id = new_exhibition(client, headers)
    res = client.put(f"{BASE}/{draft_id}/like", headers=headers)
    assert res.status_code == 422 and res.json()["code"] == "NOT_PUBLISHED"
    assert client.put(f"{BASE}/999/like", headers=headers).status_code == 404


def test_cannot_like_what_you_cannot_see(client):
    _, author_headers = create_user(client, "author")
    _, stranger_headers = create_user(client, "stranger")
    for visibility in ("followers", "private", "link"):
        exhibition = published(client, author_headers, visibility=visibility)
        res = client.put(f"{BASE}/{exhibition['id']}/like", headers=stranger_headers)
        assert res.status_code == 404, visibility


def test_hidden_like_count(client):
    _, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers, show_like_count=False)
    artwork = first_artwork(client, author_headers, exhibition["id"])

    assert client.put(f"{BASE}/{exhibition['id']}/like", headers=viewer_headers).json() == {
        "is_liked": True,
        "like_count": None,
    }
    assert client.put(f"{ARTWORKS}/{artwork['id']}/like", headers=viewer_headers).json()["like_count"] is None
    viewer_view = client.get(f"{BASE}/{exhibition['id']}", headers=viewer_headers).json()
    assert viewer_view["stats"]["like_count"] is None
    assert first_artwork(client, viewer_headers, exhibition["id"])["like_count"] is None

    # 작가 본인은 숫자를 본다.
    assert client.get(f"{BASE}/{exhibition['id']}", headers=author_headers).json()["stats"]["like_count"] == 1
    assert first_artwork(client, author_headers, exhibition["id"])["like_count"] == 1


# ---------- 작품 좋아요 ----------


def test_like_artwork(client):
    _, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers)
    artwork = first_artwork(client, author_headers, exhibition["id"])
    assert (artwork["like_count"], artwork["is_liked"]) == (0, False)
    url = f"{ARTWORKS}/{artwork['id']}/like"

    assert client.put(url, headers=viewer_headers).json() == {"is_liked": True, "like_count": 1}
    detail = client.get(f"{ARTWORKS}/{artwork['id']}", headers=viewer_headers).json()
    assert (detail["like_count"], detail["is_liked"]) == (1, True)
    anonymous = client.get(f"{ARTWORKS}/{artwork['id']}").json()
    assert (anonymous["like_count"], anonymous["is_liked"]) == (1, False)

    # 전시회 좋아요와는 따로 센다.
    assert client.get(f"{BASE}/{exhibition['id']}").json()["stats"]["like_count"] == 0
    assert client.delete(url, headers=viewer_headers).json() == {"is_liked": False, "like_count": 0}


def test_imported_copy_does_not_keep_likes(client):
    _, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers)
    artwork = first_artwork(client, author_headers, exhibition["id"])
    client.put(f"{ARTWORKS}/{artwork['id']}/like", headers=viewer_headers)

    target_id = new_exhibition(client, author_headers)
    res = client.post(
        f"{BASE}/{target_id}/artworks/import", headers=author_headers, json={"artwork_ids": [artwork["id"]]}
    )
    assert res.json()["items"][0]["like_count"] == 0


# ---------- 링크 공개 ----------


def test_link_exhibition_with_share_slug(client):
    _, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers, visibility="link")
    slug = exhibition["share_slug"]
    artwork = first_artwork(client, author_headers, exhibition["id"])

    # 공유 링크 없이 id로는 볼 수 없다.
    assert client.get(f"{BASE}/{exhibition['id']}/artworks", headers=viewer_headers).status_code == 404
    assert client.get(f"{ARTWORKS}/{artwork['id']}", headers=viewer_headers).status_code == 404
    assert client.put(f"{BASE}/{exhibition['id']}/like", headers=viewer_headers).status_code == 404
    wrong = {"share_slug": "wrong"}
    assert client.get(f"{BASE}/{exhibition['id']}/artworks", headers=viewer_headers, params=wrong).status_code == 404

    params = {"share_slug": slug}
    assert client.get(f"{BASE}/{exhibition['id']}/artworks", params=params).status_code == 200
    assert client.get(f"{ARTWORKS}/{artwork['id']}", params=params).status_code == 200
    res = client.put(f"{BASE}/{exhibition['id']}/like", headers=viewer_headers, params=params)
    assert res.json()["is_liked"] is True
    res = client.put(f"{ARTWORKS}/{artwork['id']}/like", headers=viewer_headers, params=params)
    assert res.json()["is_liked"] is True


# ---------- 조회수 ----------


def view_count(client, headers, exhibition_id) -> int:
    return client.get(f"{BASE}/{exhibition_id}", headers=headers).json()["stats"]["view_count"]


def test_view_count(client, db):
    _, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers)

    # 작가 본인은 세지 않는다.
    assert view_count(client, author_headers, exhibition["id"]) == 0
    assert view_count(client, author_headers, exhibition["id"]) == 0

    # 응답에 바로 반영되고, 30분 안에 다시 보면 세지 않는다.
    assert view_count(client, viewer_headers, exhibition["id"]) == 1
    assert view_count(client, viewer_headers, exhibition["id"]) == 1
    # 로그인하지 않은 사람은 따로 센다.
    assert view_count(client, {}, exhibition["id"]) == 2
    assert view_count(client, {}, exhibition["id"]) == 2
    # 공유 링크로 봐도 같은 사람이면 세지 않는다.
    assert client.get(f"/api/v1/e/{exhibition['share_slug']}", headers=viewer_headers).json()["stats"]["view_count"] == 2

    # 30분이 지나면 다시 센다.
    for view in db.query(ExhibitionView):
        view.viewed_at = datetime.now(UTC) - timedelta(minutes=31)
    db.commit()
    assert view_count(client, viewer_headers, exhibition["id"]) == 3


def test_view_does_not_change_updated_at(client):
    _, author_headers = create_user(client, "author")
    exhibition = published(client, author_headers)
    before = client.get("/api/v1/users/me/exhibitions", headers=author_headers).json()["items"][0]
    client.get(f"{BASE}/{exhibition['id']}")
    after = client.get("/api/v1/users/me/exhibitions", headers=author_headers).json()["items"][0]
    assert after["view_count"] == 1
    assert after["updated_at"] == before["updated_at"]


def test_draft_is_not_counted(client):
    _, headers = create_user(client, "author")
    draft_id = new_exhibition(client, headers)
    assert view_count(client, headers, draft_id) == 0
