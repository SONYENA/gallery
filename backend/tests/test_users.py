import pytest

ME = "/api/v1/users/me"


def create_user(client, username="haneul"):
    password = "gallery1234"
    user = client.post(
        "/api/v1/signup",
        json={"username": username, "password": password, "password_confirm": password},
    ).json()
    token = client.post(
        "/api/v1/login", json={"identifier": username, "password": password}
    ).json()["access_token"]
    return user, {"Authorization": f"Bearer {token}"}


def test_update_profile(client):
    _, headers = create_user(client)
    res = client.patch(
        ME, headers=headers, json={"nickname": " 하늘 ", "bio": "여행과 일상을 기록하는 사진가"}
    )
    assert res.status_code == 200
    assert res.json()["nickname"] == "하늘"
    assert res.json()["bio"] == "여행과 일상을 기록하는 사진가"
    assert client.get(ME, headers=headers).json()["nickname"] == "하늘"


def test_partial_update_keeps_other_fields(client):
    _, headers = create_user(client)
    client.patch(ME, headers=headers, json={"bio": "소개"})
    res = client.patch(ME, headers=headers, json={"nickname": "새이름"})
    assert res.json()["bio"] == "소개"
    assert client.patch(ME, headers=headers, json={}).json()["nickname"] == "새이름"


@pytest.mark.parametrize("bio", ["", None])
def test_clear_bio(client, bio):
    _, headers = create_user(client)
    client.patch(ME, headers=headers, json={"bio": "소개"})
    assert client.patch(ME, headers=headers, json={"bio": bio}).json()["bio"] is None


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"nickname": None}, "nickname"),
        ({"nickname": "   "}, "nickname"),
        ({"nickname": "가" * 21}, "nickname"),
        ({"nickname": "줄\n바꿈"}, "nickname"),
        ({"bio": "가" * 51}, "bio"),
        ({"bio": "줄\n바꿈"}, "bio"),
    ],
)
def test_invalid_profile(client, body, field):
    _, headers = create_user(client)
    res = client.patch(ME, headers=headers, json=body)
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == [field]


def test_update_requires_login(client):
    assert client.patch(ME, json={"nickname": "x"}).status_code == 401


def test_public_profile_hides_private_fields(client):
    user, headers = create_user(client)
    client.patch(ME, headers=headers, json={"bio": "소개"})
    res = client.get(f"/api/v1/users/{user['id']}")
    assert res.status_code == 200
    assert res.json() == {
        "id": user["id"],
        "username": "haneul",
        "nickname": "haneul",
        "bio": "소개",
        "profile_image_url": None,
        "follower_count": 0,
        "following_count": 0,
        "exhibition_count": 0,
        "is_following": False,
        "is_me": False,
    }


def test_profile_not_found(client):
    res = client.get("/api/v1/users/999")
    assert res.status_code == 404
    assert res.json()["code"] == "USER_NOT_FOUND"
