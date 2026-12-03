from tests.test_users import ME, create_user

USERS = "/api/v1/users"


def follow(client, headers, user_id):
    return client.put(f"{USERS}/{user_id}/follow", headers=headers)


def ids(res) -> list[int]:
    return [u["id"] for u in res.json()["items"]]


def test_follow_and_unfollow(client):
    me, my_headers = create_user(client, "myself")
    author, _ = create_user(client, "author")

    res = follow(client, my_headers, author["id"])
    assert res.status_code == 200
    assert res.json() == {"user_id": author["id"], "is_following": True, "follower_count": 1}
    # 다시 눌러도 그대로
    assert follow(client, my_headers, author["id"]).json()["follower_count"] == 1

    res = client.delete(f"{USERS}/{author['id']}/follow", headers=my_headers)
    assert res.status_code == 200
    assert res.json() == {"user_id": author["id"], "is_following": False, "follower_count": 0}
    assert client.delete(f"{USERS}/{author['id']}/follow", headers=my_headers).status_code == 200


def test_cannot_follow_self_or_missing_user(client):
    me, headers = create_user(client, "myself")
    res = follow(client, headers, me["id"])
    assert res.status_code == 422 and res.json()["code"] == "CANNOT_FOLLOW_SELF"
    assert follow(client, headers, 999).status_code == 404
    assert client.delete(f"{USERS}/999/follow", headers=headers).status_code == 404


def test_login_required(client):
    author, _ = create_user(client, "author")
    for res in (
        client.put(f"{USERS}/{author['id']}/follow"),
        client.delete(f"{USERS}/{author['id']}/follow"),
        client.get(f"{USERS}/{author['id']}/following"),
        client.get(f"{USERS}/{author['id']}/followers"),
    ):
        assert res.status_code == 401


def test_lists(client):
    me, my_headers = create_user(client, "myself")
    a, a_headers = create_user(client, "aaaa")
    b, b_headers = create_user(client, "bbbb")
    c, _ = create_user(client, "cccc")
    follow(client, my_headers, a["id"])
    follow(client, my_headers, b["id"])
    follow(client, my_headers, c["id"])
    follow(client, a_headers, me["id"])  # a와는 맞이웃
    follow(client, b_headers, a["id"])

    following = client.get(f"{USERS}/{me['id']}/following", headers=my_headers)
    assert following.json()["total"] == 3
    assert ids(following) == [c["id"], b["id"], a["id"]]  # 최근 추가한 순서
    assert all(u["is_following"] for u in following.json()["items"])

    followers = client.get(f"{USERS}/{me['id']}/followers", headers=my_headers).json()
    assert followers["total"] == 1
    assert followers["items"][0]["id"] == a["id"] and followers["items"][0]["is_following"] is True

    # 다른 사람 목록에서는 '내가' 이웃 추가했는지 표시한다.
    a_followers = client.get(f"{USERS}/{a['id']}/followers", headers=my_headers).json()["items"]
    assert {u["id"]: (u["is_following"], u["is_me"]) for u in a_followers} == {
        me["id"]: (False, True),
        b["id"]: (True, False),
    }

    page = client.get(f"{USERS}/{me['id']}/following", headers=my_headers, params={"limit": 2, "offset": 2})
    assert page.json()["total"] == 3 and ids(page) == [a["id"]]
    assert client.get(f"{USERS}/{me['id']}/following", headers=my_headers, params={"limit": 0}).status_code == 422
    assert client.get(f"{USERS}/999/following", headers=my_headers).status_code == 404


def test_profile_counts(client):
    me, my_headers = create_user(client, "myself")
    author, author_headers = create_user(client, "author")
    follow(client, my_headers, author["id"])

    anonymous = client.get(f"{USERS}/{author['id']}").json()
    assert (anonymous["follower_count"], anonymous["is_following"], anonymous["is_me"]) == (1, False, False)
    mine = client.get(f"{USERS}/{author['id']}", headers=my_headers).json()
    assert mine["is_following"] is True
    assert client.get(f"{USERS}/{author['id']}", headers=author_headers).json()["is_me"] is True

    me_res = client.get(ME, headers=my_headers).json()
    assert (me_res["follower_count"], me_res["following_count"]) == (0, 1)
    patched = client.patch(ME, headers=author_headers, json={"bio": "소개"}).json()
    assert (patched["follower_count"], patched["following_count"]) == (1, 0)


def test_follow_opens_followers_only_exhibition(client):
    from tests.test_exhibitions import published

    viewer, viewer_headers = create_user(client, "viewer")
    author, author_headers = create_user(client, "author")
    exhibition = published(client, author_headers, visibility="followers")
    url = f"/api/v1/exhibitions/{exhibition['id']}"
    assert client.get(url, headers=viewer_headers).status_code == 404
    follow(client, viewer_headers, author["id"])
    assert client.get(url, headers=viewer_headers).status_code == 200
    client.delete(f"{USERS}/{author['id']}/follow", headers=viewer_headers)
    assert client.get(url, headers=viewer_headers).status_code == 404


def test_deleting_user_removes_follows(client, db):
    from follows.models import Follow
    from users.models import User

    me, my_headers = create_user(client, "myself")
    author, _ = create_user(client, "author")
    follow(client, my_headers, author["id"])
    db.delete(db.get(User, author["id"]))
    db.commit()
    assert db.query(Follow).count() == 0
