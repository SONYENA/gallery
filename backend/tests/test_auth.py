from datetime import UTC, datetime, timedelta

import jwt
import pytest

from core.config import get_settings
from users import repository

SIGNUP = "/api/v1/signup"
LOGIN = "/api/v1/login"
ME = "/api/v1/users/me"
PASSWORD = "gallery1234"


def signup(client, username="gallery_user", password=PASSWORD, confirm=None):
    return client.post(
        SIGNUP,
        json={
            "username": username,
            "password": password,
            "password_confirm": password if confirm is None else confirm,
        },
    )


def login(client, identifier="gallery_user", password=PASSWORD):
    return client.post(LOGIN, json={"identifier": identifier, "password": password})


def test_signup_hashes_password(client, db):
    res = signup(client)
    assert res.status_code == 201
    assert set(res.json()) == {"id", "username", "nickname", "bio", "profile_image_url", "email", "created_at"}
    assert res.json()["nickname"] == "gallery_user"
    stored = repository.get_by_username(db, "gallery_user").password_hash
    assert stored.startswith("$argon2id$")


def test_signup_rejects_duplicate_ignoring_case(client):
    signup(client)
    res = signup(client, username="Gallery_User")
    assert res.status_code == 409
    assert res.json()["errors"][0]["field"] == "username"


def test_concurrent_signup_returns_409(client, monkeypatch):
    signup(client)
    monkeypatch.setattr(repository, "get_by_username", lambda *_: None)
    assert signup(client).status_code == 409


def test_password_mismatch_does_not_echo_password(client):
    res = signup(client, confirm="different1234")
    assert res.status_code == 422
    assert res.json()["errors"] == [
        {"field": "password_confirm", "message": "비밀번호가 일치하지 않습니다."}
    ]
    assert PASSWORD not in res.text and "different1234" not in res.text


@pytest.mark.parametrize("username", ["abc", "a" * 21, "user@name", "한글아이디", ""])
def test_invalid_username(client, username):
    res = signup(client, username=username)
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["username"]


def test_short_password_reports_only_password(client):
    res = signup(client, password="short")
    assert [e["field"] for e in res.json()["errors"]] == ["password"]


def test_login_by_username_and_read_me(client):
    signup(client)
    res = login(client, identifier=" Gallery_User ")
    assert res.status_code == 200
    token = res.json()["access_token"]
    me = client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "gallery_user"


def test_login_by_email(client, db):
    signup(client)
    repository.get_by_username(db, "gallery_user").email = "User@Example.com"
    db.commit()
    assert login(client, identifier="user@example.COM").status_code == 200


def test_login_failures_are_indistinguishable(client):
    signup(client)
    wrong_password = login(client, password="wrong-password")
    unknown_user = login(client, identifier="nobody")
    dummy = login(client, identifier="nobody", password="dummy-password")
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json() == dummy.json()


def test_login_requires_fields(client):
    res = login(client, identifier="", password="")
    assert res.status_code == 422
    assert {e["field"] for e in res.json()["errors"]} == {"identifier", "password"}


def test_malformed_json(client):
    res = client.post(LOGIN, content="{", headers={"Content-Type": "application/json"})
    assert res.status_code == 422
    assert res.json()["errors"][0]["field"] == "body"


def test_me_rejects_missing_invalid_and_expired_tokens(client):
    signup(client)
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) - timedelta(minutes=1)},
        get_settings().jwt_secret_key,
        algorithm="HS256",
    )
    assert client.get(ME).status_code == 401
    for token in ("garbage", expired):
        res = client.get(ME, headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 401


def test_framework_errors_use_common_format(client):
    not_found = client.get("/api/v1/nope")
    assert not_found.status_code == 404
    assert not_found.json() == {
        "code": "NOT_FOUND",
        "message": "요청한 주소를 찾을 수 없습니다.",
        "errors": [],
    }
    assert client.get(LOGIN).json()["code"] == "METHOD_NOT_ALLOWED"
    bad = client.post(LOGIN, content=b"\xff", headers={"Content-Type": "application/json"})
    assert bad.status_code in (400, 422) and "code" in bad.json()
