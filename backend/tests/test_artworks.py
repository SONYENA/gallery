import pytest

from artworks.models import Artwork, Tag
from tests.test_exhibitions import BASE, new_exhibition, people, published  # noqa: F401
from tests.test_uploads import make_image, upload
from tests.test_users import create_user

ARTWORKS = "/api/v1/artworks"


def add_artwork(client, headers, exhibition_id, **fields) -> dict:
    image = upload(client, headers, make_image()).json()
    body = {"image_id": image["id"], "title": "바다의 오후"} | fields
    res = client.post(f"{BASE}/{exhibition_id}/artworks", headers=headers, json=body)
    assert res.status_code == 201, res.json()
    return res.json()


def list_artworks(client, headers, exhibition_id) -> list[dict]:
    return client.get(f"{BASE}/{exhibition_id}/artworks", headers=headers).json()["items"]


# ---------- 추가·수정 ----------


def test_add_artwork(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    image = upload(client, headers, make_image()).json()
    res = client.post(
        f"{BASE}/{exhibition_id}/artworks",
        headers=headers,
        json={
            "image_id": image["id"],
            "title": " 바다의 오후 ",
            "description": "수평선 위로\n부서지던 빛",
            "year": 2024,
            "medium": "디지털 사진",
            "width_cm": 60,
            "height_cm": 40.5,
            "tags": ["#바다", " 여름 ", "노을", "바다"],
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["position"] == 1
    assert body["title"] == "바다의 오후"
    assert body["image"] == image
    assert (body["width_cm"], body["height_cm"]) == (60, 40.5)
    # #·공백 정리, 중복 제거, 입력 순서 유지
    assert body["tags"] == ["바다", "여름", "노을"]
    assert body["style"] == {
        "frame": "none",
        "mat": "none",
        "caption_position": "bottom",
        "display_size": "medium",
        "spotlight": False,
    }
    assert add_artwork(client, headers, exhibition_id)["position"] == 2


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"title": "가" * 61}, "title"),
        ({"title": "줄\n바꿈"}, "title"),
        ({"year": 3000}, "year"),
        ({"width_cm": 0}, "width_cm"),
        ({"tags": ["두 단어"]}, "tags"),
        ({"tags": ["#"]}, "tags"),
        ({"tags": [f"t{i}" for i in range(11)]}, "tags"),
    ],
)
def test_invalid_artwork(client, body, field):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    image = upload(client, headers, make_image()).json()
    res = client.post(
        f"{BASE}/{exhibition_id}/artworks",
        headers=headers,
        json={"image_id": image["id"], "title": "작품"} | body,
    )
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == [field]


def test_cannot_use_someone_elses_image(client):
    _, owner_headers = create_user(client, "owner")
    _, other_headers = create_user(client, "other")
    image = upload(client, owner_headers, make_image()).json()
    exhibition_id = new_exhibition(client, other_headers)
    res = client.post(
        f"{BASE}/{exhibition_id}/artworks",
        headers=other_headers,
        json={"image_id": image["id"], "title": "작품"},
    )
    assert res.status_code == 422 and res.json()["code"] == "IMAGE_NOT_FOUND"


def test_update_artwork(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    artwork = add_artwork(client, headers, exhibition_id, year=2024, tags=["바다", "여름"])
    url = f"{ARTWORKS}/{artwork['id']}"

    res = client.patch(url, headers=headers, json={"title": "새 제목", "tags": ["노을"], "year": None})
    assert res.status_code == 200
    assert res.json()["title"] == "새 제목"
    assert res.json()["tags"] == ["노을"]
    assert res.json()["year"] is None
    assert client.patch(url, headers=headers, json={"tags": []}).json()["tags"] == []

    for body in ({"image_id": None}, {"tags": None}):
        assert client.patch(url, headers=headers, json=body).status_code == 422
    # 제목은 비울 수 있다 (null이나 빈 글자 → null).
    assert client.patch(url, headers=headers, json={"title": None}).json()["title"] is None
    client.patch(url, headers=headers, json={"title": "다시"})
    assert client.patch(url, headers=headers, json={"title": "  "}).json()["title"] is None


def test_tags_are_shared_rows(client, db):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    add_artwork(client, headers, exhibition_id, tags=["바다", "Summer"])
    add_artwork(client, headers, exhibition_id, tags=["summer", "바다"])
    # 같은 이름은 한 번만 저장된다 (영문은 소문자로).
    assert sorted(t.name for t in db.query(Tag)) == ["summer", "바다"]


def test_style(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    artwork = add_artwork(client, headers, exhibition_id)
    url = f"{ARTWORKS}/{artwork['id']}/style"

    res = client.patch(url, headers=headers, json={"frame": "wood", "mat": "normal", "spotlight": True})
    assert res.json()["style"] == {
        "frame": "wood",
        "mat": "normal",
        "caption_position": "bottom",
        "display_size": "medium",
        "spotlight": True,
    }
    for body in ({"frame": "silver"}, {"spotlight": None}, {"display_size": "huge"}):
        assert client.patch(url, headers=headers, json=body).status_code == 422


# ---------- 삭제와 순서 ----------


def test_delete_shifts_positions(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    first, second, third = (add_artwork(client, headers, exhibition_id, title=t) for t in "ABC")
    assert client.delete(f"{ARTWORKS}/{second['id']}", headers=headers).status_code == 204
    items = list_artworks(client, headers, exhibition_id)
    assert [(a["title"], a["position"]) for a in items] == [("A", 1), ("C", 2)]
    assert add_artwork(client, headers, exhibition_id, title="D")["position"] == 3


def test_published_exhibition_keeps_at_least_one_artwork(client):
    _, headers = create_user(client)
    exhibition = published(client, headers)
    only = list_artworks(client, headers, exhibition["id"])[0]
    res = client.delete(f"{ARTWORKS}/{only['id']}", headers=headers)
    assert res.status_code == 422 and res.json()["code"] == "LAST_ARTWORK"

    extra = add_artwork(client, headers, exhibition["id"])
    assert client.delete(f"{ARTWORKS}/{only['id']}", headers=headers).status_code == 204
    assert list_artworks(client, headers, exhibition["id"])[0]["id"] == extra["id"]


def test_deleting_exhibition_deletes_artworks(client, db):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    add_artwork(client, headers, exhibition_id, tags=["바다"])
    client.delete(f"{BASE}/{exhibition_id}", headers=headers)
    assert db.query(Artwork).count() == 0


# ---------- 불러오기 (복사) ----------


def test_import_copies(client):
    _, headers = create_user(client)
    source_id = new_exhibition(client, headers)
    original = add_artwork(client, headers, source_id, year=2024, tags=["바다", "여름"])
    client.patch(f"{ARTWORKS}/{original['id']}/style", headers=headers, json={"frame": "gold"})
    target_id = new_exhibition(client, headers)
    add_artwork(client, headers, target_id, title="기존 작품")

    mine = client.get("/api/v1/users/me/artworks", headers=headers, params={"exclude_exhibition_id": target_id})
    assert [a["id"] for a in mine.json()["items"]] == [original["id"]]

    res = client.post(
        f"{BASE}/{target_id}/artworks/import", headers=headers, json={"artwork_ids": [original["id"]]}
    )
    assert res.status_code == 201
    copy = res.json()["items"][0]
    assert copy["id"] != original["id"]
    assert copy["exhibition_id"] == target_id and copy["position"] == 2
    assert copy["image"] == original["image"]  # 같은 사진 파일
    assert copy["tags"] == ["바다", "여름"] and copy["style"]["frame"] == "gold"

    # 복사본을 고쳐도 원본은 그대로
    client.patch(f"{ARTWORKS}/{copy['id']}", headers=headers, json={"title": "복사본 제목"})
    client.patch(f"{ARTWORKS}/{copy['id']}/style", headers=headers, json={"frame": "black"})
    source = client.get(f"{ARTWORKS}/{original['id']}", headers=headers).json()
    assert source["title"] == "바다의 오후" and source["style"]["frame"] == "gold"

    # 원본 전시를 지워도 복사본은 남는다
    client.delete(f"{BASE}/{source_id}", headers=headers)
    assert client.get(f"{ARTWORKS}/{copy['id']}", headers=headers).status_code == 200


def test_cannot_import_someone_elses_artwork(client):
    _, owner_headers = create_user(client, "owner")
    _, other_headers = create_user(client, "other")
    theirs = add_artwork(client, owner_headers, new_exhibition(client, owner_headers))
    target_id = new_exhibition(client, other_headers)
    for ids in ([theirs["id"]], [999]):
        res = client.post(f"{BASE}/{target_id}/artworks/import", headers=other_headers, json={"artwork_ids": ids})
        assert res.status_code == 422 and res.json()["code"] == "ARTWORK_NOT_FOUND"
    assert list_artworks(client, other_headers, target_id) == []
    assert client.post(f"{BASE}/{target_id}/artworks/import", headers=other_headers, json={"artwork_ids": []}).status_code == 422


# ---------- 권한 ----------


@pytest.mark.parametrize("visibility", ["public", "followers", "private"])
def test_artworks_follow_exhibition_visibility(client, people, visibility):  # noqa: F811
    exhibition = published(client, people["author"], visibility=visibility)
    artwork = list_artworks(client, people["author"], exhibition["id"])[0]
    can_see = {"public": {"author", "follower", "stranger", "anonymous"},
               "followers": {"author", "follower"},
               "private": {"author"}}[visibility]
    for who, headers in people.items():
        detail = client.get(f"{ARTWORKS}/{artwork['id']}", headers=headers)
        listing = client.get(f"{BASE}/{exhibition['id']}/artworks", headers=headers)
        assert (detail.status_code == 200) == (who in can_see), (who, "detail")
        assert (listing.status_code == 200) == (who in can_see), (who, "list")


def test_draft_artworks_hidden_from_others(client, people):  # noqa: F811
    exhibition_id = new_exhibition(client, people["author"])
    artwork = add_artwork(client, people["author"], exhibition_id)
    assert client.get(f"{ARTWORKS}/{artwork['id']}", headers=people["stranger"]).status_code == 404
    assert client.get(f"{ARTWORKS}/{artwork['id']}").status_code == 404


def test_only_author_can_change_artworks(client, people):  # noqa: F811
    exhibition = published(client, people["author"])
    artwork = list_artworks(client, people["author"], exhibition["id"])[0]
    other = people["stranger"]
    image = upload(client, other, make_image()).json()
    assert client.post(f"{BASE}/{exhibition['id']}/artworks", headers=other, json={"image_id": image["id"], "title": "x"}).status_code == 404
    assert client.patch(f"{ARTWORKS}/{artwork['id']}", headers=other, json={"title": "x"}).status_code == 404
    assert client.patch(f"{ARTWORKS}/{artwork['id']}/style", headers=other, json={"frame": "gold"}).status_code == 404
    assert client.delete(f"{ARTWORKS}/{artwork['id']}", headers=other).status_code == 404
    assert client.post(f"{BASE}/{exhibition['id']}/artworks/import", headers=other, json={"artwork_ids": [artwork["id"]]}).status_code == 404
    assert client.get(f"{ARTWORKS}/{artwork['id']}", headers=people["author"]).json()["title"] == "바다의 오후"


# ---------- 여러 장 한번에 추가, 스타일 한번에 바꾸기 (D1) ----------


def test_create_without_title(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    image = upload(client, headers, make_image()).json()
    for body in ({"image_id": image["id"]}, {"image_id": image["id"], "title": " "}):
        res = client.post(f"{BASE}/{exhibition_id}/artworks", headers=headers, json=body)
        assert res.status_code == 201 and res.json()["title"] is None


def test_bulk_create(client):
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    existing = add_artwork(client, headers, exhibition_id, title="기존")
    images = [upload(client, headers, make_image()).json() for _ in range(3)]

    res = client.post(
        f"{BASE}/{exhibition_id}/artworks/bulk",
        headers=headers,
        json={"image_ids": [images[2]["id"], images[0]["id"], images[1]["id"], images[0]["id"]]},
    )
    assert res.status_code == 201
    created = res.json()["items"]
    # 보낸 순서대로 맨 뒤에, 같은 사진은 한 번만
    assert [a["image"]["id"] for a in created] == [images[2]["id"], images[0]["id"], images[1]["id"]]
    assert [a["position"] for a in created] == [2, 3, 4]
    assert all(a["title"] is None and a["tags"] == [] for a in created)
    assert [a["id"] for a in list_artworks(client, headers, exhibition_id)][0] == existing["id"]
    blocks = client.get(f"{BASE}/{exhibition_id}/blocks", headers=headers).json()["items"]
    assert [b["artwork"]["id"] for b in blocks] == [existing["id"]] + [a["id"] for a in created]

    # 제목은 카드에서 나중에 채운다.
    res = client.patch(f"{ARTWORKS}/{created[0]['id']}", headers=headers, json={"title": "바다", "year": 2024})
    assert res.json()["title"] == "바다"


def test_bulk_create_is_all_or_nothing(client):
    _, headers = create_user(client, "owner")
    _, other_headers = create_user(client, "other")
    exhibition_id = new_exhibition(client, headers)
    mine = upload(client, headers, make_image()).json()
    theirs = upload(client, other_headers, make_image()).json()
    res = client.post(
        f"{BASE}/{exhibition_id}/artworks/bulk", headers=headers, json={"image_ids": [mine["id"], theirs["id"]]}
    )
    assert res.status_code == 422 and res.json()["code"] == "IMAGE_NOT_FOUND"
    assert res.json()["errors"][0]["field"] == "image_ids"
    assert list_artworks(client, headers, exhibition_id) == []
    for ids in ([], list(range(1, 32))):
        assert client.post(f"{BASE}/{exhibition_id}/artworks/bulk", headers=headers, json={"image_ids": ids}).status_code == 422
    # 남의 전시회에는 추가할 수 없다.
    assert client.post(
        f"{BASE}/{exhibition_id}/artworks/bulk", headers=other_headers, json={"image_ids": [theirs["id"]]}
    ).status_code == 404


def test_bulk_create_respects_limit(client, monkeypatch):
    import artworks.service

    monkeypatch.setattr(artworks.service, "MAX_ARTWORKS_PER_EXHIBITION", 2)
    _, headers = create_user(client)
    exhibition_id = new_exhibition(client, headers)
    images = [upload(client, headers, make_image()).json()["id"] for _ in range(3)]
    res = client.post(f"{BASE}/{exhibition_id}/artworks/bulk", headers=headers, json={"image_ids": images})
    assert res.status_code == 422 and res.json()["code"] == "TOO_MANY_ARTWORKS"


def test_style_all(client):
    _, headers = create_user(client, "owner")
    _, other_headers = create_user(client, "other")
    exhibition_id = new_exhibition(client, headers)
    first = add_artwork(client, headers, exhibition_id)
    second = add_artwork(client, headers, exhibition_id)
    client.patch(f"{ARTWORKS}/{second['id']}/style", headers=headers, json={"mat": "wide"})

    url = f"{BASE}/{exhibition_id}/artworks/style"
    res = client.patch(url, headers=headers, json={"frame": "wood", "caption_position": "right"})
    assert res.status_code == 200
    styles = {a["id"]: a["style"] for a in res.json()["items"]}
    assert styles[first["id"]]["mat"] == "none" and styles[second["id"]]["mat"] == "wide"  # 안 보낸 항목은 그대로
    assert all(s["frame"] == "wood" and s["caption_position"] == "right" for s in styles.values())

    assert client.patch(url, headers=headers, json={"frame": "silver"}).status_code == 422
    assert client.patch(url, headers=other_headers, json={"frame": "gold"}).status_code == 404
