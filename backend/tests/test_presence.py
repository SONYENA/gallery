from datetime import UTC, datetime, timedelta

from likes.models import ExhibitionPresence
from likes.service import cleanup_presence
from tests.test_exhibitions import BASE, new_exhibition, published
from tests.test_users import create_user


def beat(client, exhibition_id, headers=None, **params):
    res = client.post(f"{BASE}/{exhibition_id}/presence", headers=headers or {}, params=params)
    assert res.status_code == 200, res.json()
    return res.json()["live_viewer_count"]


def live(client, exhibition_id, headers=None):
    return client.get(f"{BASE}/{exhibition_id}", headers=headers or {}).json()["stats"]["live_viewer_count"]


def test_live_viewers(client, db):
    _, author = create_user(client, "author")
    _, a = create_user(client, "viewer1")
    _, b = create_user(client, "viewer2")
    exhibition = published(client, author)
    eid = exhibition["id"]

    assert beat(client, eid, a) == 1
    assert beat(client, eid, a) == 1  # 같은 사람은 한 번
    assert beat(client, eid, b) == 2
    assert beat(client, eid) == 3  # 로그인 안 한 사람
    assert beat(client, eid, author) == 3  # 작가 본인은 세지 않는다
    assert live(client, eid) == 3

    # 1분 넘게 신호가 없으면 빠진다.
    for row in db.query(ExhibitionPresence):
        row.last_seen_at = datetime.now(UTC) - timedelta(seconds=90)
    db.commit()
    assert beat(client, eid, a) == 1


def test_hidden_live_count(client):
    _, author = create_user(client, "author")
    _, viewer = create_user(client, "viewer1")
    exhibition = published(client, author, show_live_viewers=False)
    assert beat(client, exhibition["id"], viewer) is None
    assert live(client, exhibition["id"], viewer) is None
    assert live(client, exhibition["id"], author) == 1  # 작가 본인은 본다


def test_presence_needs_open_exhibition(client):
    _, author = create_user(client, "author")
    _, viewer = create_user(client, "viewer1")
    draft_id = new_exhibition(client, author)
    assert client.post(f"{BASE}/{draft_id}/presence", headers=viewer).status_code == 404
    private = published(client, author, visibility="private")
    assert client.post(f"{BASE}/{private['id']}/presence", headers=viewer).status_code == 404
    link = published(client, author, visibility="link")
    assert client.post(f"{BASE}/{link['id']}/presence").status_code == 404
    assert beat(client, link["id"], share_slug=link["share_slug"]) == 1


def test_cleanup(client, db):
    _, author = create_user(client, "author")
    exhibition = published(client, author)
    beat(client, exhibition["id"])
    beat(client, exhibition["id"], create_user(client, "viewer1")[1])
    db.query(ExhibitionPresence).first().last_seen_at = datetime.now(UTC) - timedelta(minutes=11)
    db.commit()
    assert cleanup_presence(db) == 1
    assert db.query(ExhibitionPresence).count() == 1
