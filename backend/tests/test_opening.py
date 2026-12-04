from datetime import UTC, datetime, timedelta

import pytest

from exhibitions.opening import run_due
from tests.test_exhibitions import BASE, make_ready, new_exhibition
from tests.test_users import create_user

API = "/api/v1"


def iso(dt: datetime) -> str:
    return dt.isoformat()


def run(db, now: datetime) -> dict:
    """백그라운드 작업을 직접 실행한다. 테스트는 세션을 같이 쓰므로 다음 요청이 새로 읽게 비운다."""
    result = run_due(db, now)
    db.expire_all()
    return result


def ready_exhibition(client, headers, **settings) -> int:
    exhibition_id = new_exhibition(client, headers)
    make_ready(client, headers, exhibition_id, **settings)
    return exhibition_id


def schedule(client, headers, exhibition_id, opens_at: datetime, **options):
    return client.post(
        f"{BASE}/{exhibition_id}/schedule", headers=headers, json={"opens_at": iso(opens_at)} | options
    )


def notifications(client, headers) -> list[dict]:
    return client.get(f"{API}/notifications", headers=headers).json()["items"]


@pytest.fixture
def people(client):
    author, author_headers = create_user(client, "author")
    follower, follower_headers = create_user(client, "follower")
    waiter, waiter_headers = create_user(client, "waiter")
    client.put(f"{API}/users/{author['id']}/follow", headers=follower_headers)
    client.post(f"{API}/notifications/read-all", headers=author_headers)
    return {"author": author_headers, "follower": follower_headers, "waiter": waiter_headers}


# ---------- 예약 ----------


def test_schedule(client):
    _, headers = create_user(client, "author")
    exhibition_id = ready_exhibition(client, headers)
    opens_at = datetime.now(UTC) + timedelta(days=3)
    res = schedule(client, headers, exhibition_id, opens_at, notify_followers=False, show_live_viewers=False)
    assert res.status_code == 200, res.json()
    body = res.json()
    assert body["status"] == "scheduled" and body["share_slug"] and body["published_at"] is None
    assert body["opening"]["notify_followers"] is False
    assert body["opening"]["show_poster_before_open"] is True
    assert (body["opening"]["waiting_count"], body["opening"]["is_waiting"]) == (0, False)
    assert datetime.fromisoformat(body["opening"]["opens_at"]) == opens_at
    assert body["settings"]["show_live_viewers"] is False
    assert body["artwork_count"] == 1

    mine = client.get(f"{API}/users/me/exhibitions", headers=headers).json()
    assert mine["counts"] == {"all": 1, "published": 0, "draft": 0, "scheduled": 1}
    assert [e["id"] for e in client.get(f"{API}/users/me/exhibitions", headers=headers, params={"status": "scheduled"}).json()["items"]] == [exhibition_id]

    # 다시 보내면 시각이 바뀐다.
    later = opens_at + timedelta(days=1)
    res = schedule(client, headers, exhibition_id, later)
    assert datetime.fromisoformat(res.json()["opening"]["opens_at"]) == later


def test_naive_time_is_korean_time(client):
    _, headers = create_user(client, "author")
    exhibition_id = ready_exhibition(client, headers)
    kst = timezone_kst()
    local = (datetime.now(kst) + timedelta(days=2)).replace(tzinfo=None, microsecond=0)
    res = client.post(f"{BASE}/{exhibition_id}/schedule", headers=headers, json={"opens_at": local.isoformat()})
    opens_at = datetime.fromisoformat(res.json()["opening"]["opens_at"])
    assert opens_at == local.replace(tzinfo=kst)


def timezone_kst():
    from exhibitions.service import KST

    return KST


@pytest.mark.parametrize(
    ("delta", "code"),
    [(timedelta(minutes=-5), "INVALID_OPEN_TIME"), (timedelta(days=400), "INVALID_OPEN_TIME")],
)
def test_invalid_open_time(client, delta, code):
    _, headers = create_user(client, "author")
    exhibition_id = ready_exhibition(client, headers)
    res = schedule(client, headers, exhibition_id, datetime.now(UTC) + delta)
    assert res.status_code == 422 and res.json()["code"] == code
    assert res.json()["errors"][0]["field"] == "opens_at"


def test_schedule_rules(client):
    _, headers = create_user(client, "author")
    later = datetime.now(UTC) + timedelta(days=2)
    # 필수 항목이 없으면 예약할 수 없다.
    res = schedule(client, headers, new_exhibition(client, headers), later)
    assert res.status_code == 422 and res.json()["code"] == "EXHIBITION_NOT_READY"
    # 이미 발행한 전시는 예약할 수 없다.
    published_id = ready_exhibition(client, headers)
    client.post(f"{BASE}/{published_id}/publish", headers=headers)
    res = schedule(client, headers, published_id, later)
    assert res.status_code == 422 and res.json()["code"] == "ALREADY_PUBLISHED"
    # 남의 전시는 404
    _, other = create_user(client, "other")
    assert schedule(client, other, ready_exhibition(client, headers), later).status_code == 404


def test_cancel(client):
    _, headers = create_user(client, "author")
    exhibition_id = ready_exhibition(client, headers)
    schedule(client, headers, exhibition_id, datetime.now(UTC) + timedelta(days=2))
    res = client.delete(f"{BASE}/{exhibition_id}/schedule", headers=headers)
    assert res.status_code == 200 and res.json()["status"] == "draft" and res.json()["opening"] is None
    res = client.delete(f"{BASE}/{exhibition_id}/schedule", headers=headers)
    assert res.status_code == 422 and res.json()["code"] == "NOT_SCHEDULED"


def test_scheduled_keeps_required_fields_and_last_artwork(client):
    _, headers = create_user(client, "author")
    exhibition_id = ready_exhibition(client, headers)
    schedule(client, headers, exhibition_id, datetime.now(UTC) + timedelta(days=2))
    res = client.patch(f"{BASE}/{exhibition_id}", headers=headers, json={"title": None})
    assert res.status_code == 422 and res.json()["code"] == "EXHIBITION_NOT_READY"
    artwork = client.get(f"{BASE}/{exhibition_id}/artworks", headers=headers).json()["items"][0]
    res = client.delete(f"{API}/artworks/{artwork['id']}", headers=headers)
    assert res.status_code == 422 and res.json()["code"] == "LAST_ARTWORK"


# ---------- 오픈 전 (E3) ----------


def test_teaser_before_open(client):
    _, headers = create_user(client, "author")
    _, viewer = create_user(client, "viewer")
    exhibition_id = ready_exhibition(client, headers)
    schedule(client, headers, exhibition_id, datetime.now(UTC) + timedelta(days=3))

    res = client.get(f"{BASE}/{exhibition_id}", headers=viewer)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "scheduled" and body["opening"]["waiting_count"] == 0
    assert body["title"] == "스물셋의 여름" and body["artwork_count"] == 1
    assert body["stats"]["view_count"] == 0  # 오픈 전에는 조회수를 세지 않는다
    assert client.get(f"{API}/e/{body['share_slug']}").status_code == 200

    # 작품·구성·방명록·좋아요는 오픈 후에
    artwork_id = client.get(f"{BASE}/{exhibition_id}/artworks", headers=headers).json()["items"][0]["id"]
    for res in (
        client.get(f"{BASE}/{exhibition_id}/artworks", headers=viewer),
        client.get(f"{BASE}/{exhibition_id}/blocks", headers=viewer),
        client.get(f"{API}/artworks/{artwork_id}", headers=viewer),
        client.get(f"{BASE}/{exhibition_id}/guestbook", headers=viewer),
        client.put(f"{BASE}/{exhibition_id}/like", headers=viewer),
        client.get(f"{API}/artworks/{artwork_id}/comments", headers=viewer),
    ):
        assert res.status_code == 404

    # 목록에도 아직 나오지 않는다.
    assert client.get(f"{API}/exhibitions").json()["total"] == 0
    assert client.get(f"{API}/users/me/exhibitions", headers=headers).json()["items"][0]["status"] == "scheduled"


def test_hidden_poster(client):
    _, headers = create_user(client, "author")
    _, viewer = create_user(client, "viewer")
    exhibition_id = ready_exhibition(client, headers)
    schedule(client, headers, exhibition_id, datetime.now(UTC) + timedelta(days=3), show_poster_before_open=False)
    assert client.get(f"{BASE}/{exhibition_id}", headers=viewer).status_code == 404
    assert client.put(f"{BASE}/{exhibition_id}/open-alert", headers=viewer).status_code == 404
    assert client.get(f"{BASE}/{exhibition_id}", headers=headers).status_code == 200  # 작가는 본다


def test_teaser_follows_visibility(client, people):
    exhibition_id = ready_exhibition(client, people["author"], visibility="followers")
    schedule(client, people["author"], exhibition_id, datetime.now(UTC) + timedelta(days=3))
    assert client.get(f"{BASE}/{exhibition_id}", headers=people["follower"]).status_code == 200
    assert client.get(f"{BASE}/{exhibition_id}", headers=people["waiter"]).status_code == 404


def test_open_alert(client, people):
    exhibition_id = ready_exhibition(client, people["author"])
    schedule(client, people["author"], exhibition_id, datetime.now(UTC) + timedelta(days=3))
    url = f"{BASE}/{exhibition_id}/open-alert"

    assert client.put(url).status_code == 401
    assert client.put(url, headers=people["waiter"]).json() == {"is_waiting": True, "waiting_count": 1}
    assert client.put(url, headers=people["waiter"]).json() == {"is_waiting": True, "waiting_count": 1}
    client.put(url, headers=people["follower"])
    detail = client.get(f"{BASE}/{exhibition_id}", headers=people["waiter"]).json()
    assert (detail["opening"]["waiting_count"], detail["opening"]["is_waiting"]) == (2, True)
    assert client.delete(url, headers=people["follower"]).json() == {"is_waiting": False, "waiting_count": 1}

    # 오픈한 전시에는 신청할 수 없다.
    published_id = ready_exhibition(client, people["author"])
    client.post(f"{BASE}/{published_id}/publish", headers=people["author"])
    res = client.put(f"{BASE}/{published_id}/open-alert", headers=people["waiter"])
    assert res.status_code == 422 and res.json()["code"] == "NOT_SCHEDULED"


# ---------- 자동 오픈과 알림 ----------


def test_reminder_and_open(client, db, people):
    now = datetime.now(UTC)
    opens_at = now + timedelta(days=3)
    exhibition_id = ready_exhibition(client, people["author"])
    schedule(client, people["author"], exhibition_id, opens_at)
    client.put(f"{BASE}/{exhibition_id}/open-alert", headers=people["waiter"])

    assert run(db, now) == {"reminded": 0, "opened": 0}
    # 하루 전: 오픈 알림을 신청한 사람에게만
    assert run(db, opens_at - timedelta(hours=23)) == {"reminded": 1, "opened": 0}
    assert run(db, opens_at - timedelta(hours=22)) == {"reminded": 0, "opened": 0}  # 한 번만
    soon = notifications(client, people["waiter"])
    assert [(n["type"], n["message"]) for n in soon] == [("exhibition_opening_soon", "author님의 전시 오픈이 D-1 남았어요")]
    assert all(n["type"] != "exhibition_opening_soon" for n in notifications(client, people["follower"]))

    # 오픈: 신청한 사람 + 이웃
    assert run(db, opens_at + timedelta(seconds=5)) == {"reminded": 0, "opened": 1}
    assert run(db, opens_at + timedelta(minutes=1)) == {"reminded": 0, "opened": 0}  # 한 번만
    detail = client.get(f"{BASE}/{exhibition_id}", headers=people["waiter"]).json()
    assert detail["status"] == "published" and detail["opening"] is None and detail["published_at"]
    for who in ("waiter", "follower"):
        opened = [n for n in notifications(client, people[who]) if n["type"] == "exhibition_opened"]
        assert len(opened) == 1, who
        assert opened[0]["message"] == "author님의 전시 스물셋의 여름이 오픈했어요"
        assert opened[0]["exhibition"]["id"] == exhibition_id
    # 작가 자신에게는 보내지 않는다.
    assert [n["type"] for n in notifications(client, people["author"])] == ["follow"]

    # 이제 작품도 보이고 목록에도 나온다.
    assert client.get(f"{BASE}/{exhibition_id}/artworks", headers=people["waiter"]).status_code == 200
    assert client.get(f"{API}/exhibitions").json()["total"] == 1


def test_no_follower_notification_when_off(client, db, people):
    opens_at = datetime.now(UTC) + timedelta(days=3)
    exhibition_id = ready_exhibition(client, people["author"])
    schedule(client, people["author"], exhibition_id, opens_at, notify_followers=False)
    client.put(f"{BASE}/{exhibition_id}/open-alert", headers=people["waiter"])
    run(db, opens_at + timedelta(seconds=1))
    assert any(n["type"] == "exhibition_opened" for n in notifications(client, people["waiter"]))
    assert not any(n["type"] == "exhibition_opened" for n in notifications(client, people["follower"]))


def test_no_reminder_within_a_day(client, db, people):
    opens_at = datetime.now(UTC) + timedelta(hours=5)
    exhibition_id = ready_exhibition(client, people["author"])
    schedule(client, people["author"], exhibition_id, opens_at)
    client.put(f"{BASE}/{exhibition_id}/open-alert", headers=people["waiter"])
    assert run(db, datetime.now(UTC)) == {"reminded": 0, "opened": 0}


def test_publish_now_from_scheduled(client, people):
    exhibition_id = ready_exhibition(client, people["author"])
    schedule(client, people["author"], exhibition_id, datetime.now(UTC) + timedelta(days=3))
    client.put(f"{BASE}/{exhibition_id}/open-alert", headers=people["waiter"])
    res = client.post(f"{BASE}/{exhibition_id}/publish", headers=people["author"])
    assert res.status_code == 200 and res.json()["status"] == "published" and res.json()["opening"] is None
    assert [n["type"] for n in notifications(client, people["waiter"])] == ["exhibition_opened"]
    assert "exhibition_opened" in [n["type"] for n in notifications(client, people["follower"])]
