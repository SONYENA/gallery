from datetime import date, timedelta

import pytest

from follows.models import Follow
from music.models import MusicTrack
from tests.test_uploads import make_image, upload
from tests.test_users import create_user

BASE = "/api/v1/exhibitions"
MINE = "/api/v1/users/me/exhibitions"

PLACE = {
    "id": "8673831",
    "name": "가나아트센터",
    "category": "문화,예술 > 문화시설 > 미술관",  # 검색 결과를 그대로 보내도 된다
    "road_address": "서울 종로구 평창30길 28",
    "address": "서울 종로구 평창동 97",
    "lat": 37.6123,
    "lng": 126.9751,
    "map_url": "http://place.map.kakao.com/8673831",
}


def new_exhibition(client, headers) -> int:
    res = client.post(BASE, headers=headers)
    assert res.status_code == 201
    return res.json()["id"]


def make_ready(client, headers, exhibition_id, **settings):
    image = upload(client, headers, make_image()).json()
    client.patch(
        f"{BASE}/{exhibition_id}",
        headers=headers,
        json={"title": "스물셋의 여름", "category": "travel", "cover_image_id": image["id"]},
    )
    client.patch(
        f"{BASE}/{exhibition_id}/design",
        headers=headers,
        json={"theme": "warm_beige", "layout": "wall"},
    )
    res = client.post(
        f"{BASE}/{exhibition_id}/artworks",
        headers=headers,
        json={"image_id": image["id"], "title": "바다의 오후"},
    )
    assert res.status_code == 201, res.json()
    if settings:
        client.patch(f"{BASE}/{exhibition_id}/settings", headers=headers, json=settings)


def published(client, headers, **settings) -> dict:
    exhibition_id = new_exhibition(client, headers)
    make_ready(client, headers, exhibition_id, **settings)
    res = client.post(f"{BASE}/{exhibition_id}/publish", headers=headers)
    assert res.status_code == 200, res.json()
    return res.json()


def add_track(db, active=True) -> int:
    track = MusicTrack(
        jamendo_id=f"j{db.query(MusicTrack).count()}",
        genre="calm",
        sort_order=0,
        title="Far and Away",
        artist="Tryad",
        duration_seconds=201,
        storage_key="music/1.mp3",
        license_name="CC BY-SA 2.5",
        license_url="http://creativecommons.org/licenses/by-sa/2.5/",
        source_url="https://www.jamendo.com/track/1",
        is_active=active,
    )
    db.add(track)
    db.commit()
    return track.id


# ---------- 생성과 저장 ----------


def test_create_draft_with_defaults(client):
    user, headers = create_user(client)
    res = client.post(BASE, headers=headers).json()
    assert res["status"] == "draft"
    assert res["is_owner"] is True
    assert res["title"] is None and res["share_slug"] is None
    assert res["owner"]["id"] == user["id"]
    assert res["settings"] == {
        "visibility": "public",
        "allow_guestbook": True,
        "show_like_count": True,
        "allow_artwork_comments": True,
        "allow_save_share": False,
        "auto_close_after_end": True,
        "show_live_viewers": True,
    }
    assert res["design"]["music"] is None and res["design"]["music_autoplay"] is True


def test_save_basic_info_partially(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    image = upload(client, headers, make_image()).json()

    res = client.patch(
        f"{BASE}/{exhibition_id}",
        headers=headers,
        json={
            "title": " 스물셋의 여름 ",
            "category": "travel",
            "cover_image_id": image["id"],
            "start_date": "2024-07-01",
            "end_date": "2024-08-31",
            "place": PLACE,
            "description": "첫 줄\n둘째 줄",
        },
    ).json()
    assert res["title"] == "스물셋의 여름"
    assert res["cover_image_url"] == image["url"]
    assert res["place"] == {k: v for k, v in PLACE.items() if k != "category"}
    assert res["description"] == "첫 줄\n둘째 줄"

    # 보낸 항목만 바뀌고, null은 비운다.
    res = client.patch(
        f"{BASE}/{exhibition_id}", headers=headers, json={"subtitle": "부제", "place": None}
    ).json()
    assert res["title"] == "스물셋의 여름" and res["subtitle"] == "부제"
    assert res["place"] is None


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"title": ""}, "title"),
        ({"title": "가" * 61}, "title"),
        ({"category": "rock"}, "category"),
        ({"start_date": "2024-13-01"}, "start_date"),
        ({"place": {**PLACE, "map_url": "javascript:alert(1)"}}, "map_url"),
        ({"place": {**PLACE, "lat": 200}}, "lat"),
        ({"place": {"address": "주소만"}}, "name"),
    ],
)
def test_invalid_basic_info(client, body, field):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    res = client.patch(f"{BASE}/{exhibition_id}", headers=headers, json=body)
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == [field]


def test_end_date_before_start_date(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    res = client.patch(
        f"{BASE}/{exhibition_id}",
        headers=headers,
        json={"start_date": "2024-08-31", "end_date": "2024-07-01"},
    )
    assert res.status_code == 422 and res.json()["code"] == "INVALID_PERIOD"
    assert client.get(f"{BASE}/{exhibition_id}", headers=headers).json()["start_date"] is None


def test_cannot_use_someone_elses_cover_image(client):
    _, owner_headers = create_user(client, "owner")
    _, other_headers = create_user(client, "other")
    image = upload(client, owner_headers, make_image()).json()
    exhibition_id = new_exhibition(client, other_headers)
    res = client.patch(
        f"{BASE}/{exhibition_id}", headers=other_headers, json={"cover_image_id": image["id"]}
    )
    assert res.status_code == 422 and res.json()["code"] == "IMAGE_NOT_FOUND"


def test_save_design_and_music(client, db):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    track_id = add_track(db)
    url = f"{BASE}/{exhibition_id}/design"

    res = client.patch(
        url,
        headers=headers,
        json={
            "theme": "dark_gallery",
            "layout": "grid",
            "background_color": "#f5f0e8",
            "font": "sans",
            "cover_style": "title_only",
            "music_track_id": track_id,
            "music_autoplay": False,
        },
    ).json()["design"]
    assert res["background_color"] == "#F5F0E8"
    assert res["music"]["title"] == "Far and Away" and res["music"]["license_name"] == "CC BY-SA 2.5"
    assert res["music_autoplay"] is False

    res = client.patch(url, headers=headers, json={"music_track_id": None}).json()["design"]
    assert res["music"] is None and res["theme"] == "dark_gallery"


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"theme": "pink"}, "theme"),
        ({"background_color": "red"}, "background_color"),
        ({"music_autoplay": None}, "music_autoplay"),
    ],
)
def test_invalid_design(client, body, field):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    res = client.patch(f"{BASE}/{exhibition_id}/design", headers=headers, json=body)
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == [field]


@pytest.mark.parametrize("active", [False, None])
def test_cannot_pick_unavailable_music(client, db, active):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    track_id = add_track(db, active=False) if active is False else 999
    res = client.patch(
        f"{BASE}/{exhibition_id}/design", headers=headers, json={"music_track_id": track_id}
    )
    assert res.status_code == 422 and res.json()["code"] == "MUSIC_NOT_FOUND"


def test_save_settings(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    url = f"{BASE}/{exhibition_id}/settings"
    res = client.patch(url, headers=headers, json={"visibility": "followers", "allow_guestbook": False})
    assert res.json()["settings"]["visibility"] == "followers"
    assert res.json()["settings"]["allow_guestbook"] is False
    assert res.json()["settings"]["show_like_count"] is True

    for body in ({"visibility": "secret"}, {"allow_guestbook": None}):
        assert client.patch(url, headers=headers, json=body).status_code == 422


# ---------- 발행 ----------


def test_publish_check_and_publish(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)

    check = client.get(f"{BASE}/{exhibition_id}/publish-check", headers=headers).json()
    assert check["ready"] is False
    assert check["checks"][0]["missing"] == ["title", "category", "cover_image_id"]
    assert check["checks"][1]["missing"] == ["theme"]
    assert check["checks"][2] == {
        "key": "artworks", "label": "작품 0점 등록", "done": False, "missing": ["artworks"],
    }
    assert check["artwork_count"] == 0

    res = client.post(f"{BASE}/{exhibition_id}/publish", headers=headers)
    assert res.status_code == 422 and res.json()["code"] == "EXHIBITION_NOT_READY"
    assert [e["field"] for e in res.json()["errors"]] == [
        "title", "category", "cover_image_id", "theme", "artworks",
    ]

    make_ready(client, headers, exhibition_id)
    check = client.get(f"{BASE}/{exhibition_id}/publish-check", headers=headers).json()
    assert check["ready"] and check["artwork_count"] == 1
    assert check["checks"][2]["label"] == "작품 1점 등록"
    first = client.post(f"{BASE}/{exhibition_id}/publish", headers=headers).json()
    assert first["status"] == "published"
    assert first["share_slug"] and first["published_at"]

    # 다시 발행해도 링크와 발행 시각은 그대로
    again = client.post(f"{BASE}/{exhibition_id}/publish", headers=headers).json()
    assert again["share_slug"] == first["share_slug"]
    assert again["published_at"] == first["published_at"]


def test_cannot_clear_required_fields_after_publish(client):
    _, headers = create_user(client)
    exhibition_id = published(client, headers)["id"]
    res = client.patch(f"{BASE}/{exhibition_id}", headers=headers, json={"title": None})
    assert res.status_code == 422 and res.json()["code"] == "EXHIBITION_NOT_READY"
    assert client.get(f"{BASE}/{exhibition_id}", headers=headers).json()["title"] == "스물셋의 여름"
    # 필수가 아닌 항목은 자유롭게 수정
    res = client.patch(f"{BASE}/{exhibition_id}", headers=headers, json={"subtitle": "새 부제"})
    assert res.status_code == 200


# ---------- 공개 범위 ----------


@pytest.fixture
def people(client, db):
    """작가, 이웃(작가를 이웃으로 추가한 사람), 이웃 아닌 사람."""
    author, author_headers = create_user(client, "author")
    follower, follower_headers = create_user(client, "follower")
    _, stranger_headers = create_user(client, "stranger")
    db.add(Follow(follower_id=follower["id"], followee_id=author["id"]))
    db.commit()
    return {
        "author": author_headers,
        "follower": follower_headers,
        "stranger": stranger_headers,
        "anonymous": {},
    }


EVERYONE = {"author", "follower", "stranger", "anonymous"}
# (공개 범위, id로 볼 수 있는 사람, 공유 링크로 볼 수 있는 사람)
VISIBILITY_CASES = [
    ("public", EVERYONE, EVERYONE),
    ("followers", {"author", "follower"}, {"author", "follower"}),
    ("link", {"author"}, EVERYONE),
    ("private", {"author"}, {"author"}),
]


@pytest.mark.parametrize(("visibility", "by_id", "by_link"), VISIBILITY_CASES)
def test_visibility(client, people, visibility, by_id, by_link):
    exhibition = published(client, people["author"], visibility=visibility)
    for who, headers in people.items():
        res = client.get(f"{BASE}/{exhibition['id']}", headers=headers)
        assert (res.status_code == 200) == (who in by_id), (who, "id")
        res = client.get(f"/api/v1/e/{exhibition['share_slug']}", headers=headers)
        assert (res.status_code == 200) == (who in by_link), (who, "link")
        if res.status_code == 404:
            assert res.json()["code"] == "EXHIBITION_NOT_FOUND"


def test_draft_is_only_visible_to_author(client, people):
    exhibition_id = new_exhibition(client, people["author"])
    for who, headers in people.items():
        res = client.get(f"{BASE}/{exhibition_id}", headers=headers)
        assert (res.status_code == 200) == (who == "author")


@pytest.mark.parametrize(("auto_close", "visible"), [(True, False), (False, True)])
def test_auto_close_after_end_date(client, people, auto_close, visible):
    exhibition = published(client, people["author"], auto_close_after_end=auto_close)
    ended = (date.today() - timedelta(days=2)).isoformat()
    client.patch(
        f"{BASE}/{exhibition['id']}",
        headers=people["author"],
        json={"start_date": "2024-01-01", "end_date": ended},
    )
    res = client.get(f"{BASE}/{exhibition['id']}", headers=people["stranger"])
    assert (res.status_code == 200) == visible
    mine = client.get(f"{BASE}/{exhibition['id']}", headers=people["author"]).json()
    assert mine["is_closed"] is (not visible)


def test_viewer_flags(client, people):
    exhibition = published(client, people["author"])
    res = client.get(f"{BASE}/{exhibition['id']}", headers=people["stranger"]).json()
    assert res["is_owner"] is False
    assert res["owner"]["username"] == "author"


def test_expired_token_on_public_page_returns_401(client, people):
    exhibition = published(client, people["author"])
    res = client.get(f"{BASE}/{exhibition['id']}", headers={"Authorization": "Bearer expired"})
    assert res.status_code == 401


# ---------- 작가 전용 ----------


def test_only_author_can_edit_publish_or_delete(client, people):
    exhibition_id = new_exhibition(client, people["author"])
    other = people["stranger"]
    for method, path, body in [
        ("patch", "", {"title": "x"}),
        ("patch", "/design", {"theme": "warm_beige"}),
        ("patch", "/settings", {"visibility": "private"}),
        ("get", "/publish-check", None),
        ("post", "/publish", None),
        ("delete", "", None),
    ]:
        kwargs = {"headers": other} | ({"json": body} if body else {})
        res = getattr(client, method)(f"{BASE}/{exhibition_id}{path}", **kwargs)
        assert res.status_code == 404, (method, path)
    assert client.patch(f"{BASE}/{exhibition_id}", json={"title": "x"}).status_code == 401


def test_my_exhibitions(client):
    _, headers = create_user(client)
    _, other_headers = create_user(client, "other")
    published(client, headers)
    published(client, headers)
    draft_id = new_exhibition(client, headers)
    new_exhibition(client, other_headers)

    res = client.get(MINE, headers=headers).json()
    assert res["counts"] == {"all": 3, "published": 2, "draft": 1, "scheduled": 0}
    assert len(res["items"]) == 3
    assert res["items"][0]["id"] == draft_id  # 최근 수정 순

    drafts = client.get(MINE, headers=headers, params={"status": "draft"}).json()
    assert [e["id"] for e in drafts["items"]] == [draft_id]
    assert drafts["counts"]["all"] == 3
    assert client.get(MINE, headers=headers, params={"status": "x"}).status_code == 422
    assert client.get(MINE).status_code == 401


def test_delete(client):
    _, headers = create_user(client)
    exhibition = published(client, headers)
    assert client.delete(f"{BASE}/{exhibition['id']}", headers=headers).status_code == 204
    assert client.get(f"{BASE}/{exhibition['id']}", headers=headers).status_code == 404
    assert client.get(f"/api/v1/e/{exhibition['share_slug']}").status_code == 404


def test_layout_is_optional(client):
    """C3 디자인에서 레이아웃 선택이 빠져서, 테마만 골라도 발행할 수 있다."""
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    image = upload(client, headers, make_image()).json()
    client.patch(
        f"{BASE}/{exhibition_id}",
        headers=headers,
        json={"title": "스물셋의 여름", "category": "travel", "cover_image_id": image["id"]},
    )
    client.patch(f"{BASE}/{exhibition_id}/design", headers=headers, json={"theme": "warm_beige"})
    client.post(f"{BASE}/{exhibition_id}/artworks", headers=headers, json={"image_id": image["id"]})
    check = client.get(f"{BASE}/{exhibition_id}/publish-check", headers=headers).json()
    assert check["ready"] is True
    res = client.post(f"{BASE}/{exhibition_id}/publish", headers=headers)
    assert res.status_code == 200 and res.json()["design"]["layout"] is None
