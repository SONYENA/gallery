from datetime import datetime, timedelta

from core.config import get_settings
from login.models import RefreshToken
from tests.test_users import create_user

LOGIN = "/api/v1/login"
REFRESH = "/api/v1/login/refresh"
LOGOUT = "/api/v1/logout"
ME = "/api/v1/users/me"


def login(client, username="haneul"):
    return client.post(
        LOGIN, json={"identifier": username, "password": "gallery1234"}
    ).json()


def refresh(client, token):
    return client.post(REFRESH, json={"refresh_token": token})


def test_login_returns_refresh_token(client, db):
    create_user(client)
    body = login(client)
    settings = get_settings()
    assert body["expires_in"] == settings.access_token_expire_minutes * 60
    assert body["refresh_expires_in"] == settings.refresh_token_expire_days * 86400
    # DB에는 원문이 아니라 해시만 저장된다.
    stored = [t.token_hash for t in db.query(RefreshToken)]
    assert body["refresh_token"] not in stored


def test_refresh_rotates_tokens(client):
    create_user(client)
    first = login(client)
    res = refresh(client, first["refresh_token"])
    assert res.status_code == 200
    second = res.json()
    assert second["refresh_token"] != first["refresh_token"]

    me = client.get(ME, headers={"Authorization": f"Bearer {second['access_token']}"})
    assert me.status_code == 200
    assert refresh(client, second["refresh_token"]).status_code == 200


def test_reused_token_logs_out_every_device(client):
    create_user(client)
    phone = login(client)
    laptop = login(client)
    stolen = phone["refresh_token"]

    new_phone = refresh(client, stolen).json()
    res = refresh(client, stolen)  # 이미 쓴 토큰이 다시 들어옴
    assert res.status_code == 401
    assert res.json()["code"] == "INVALID_REFRESH_TOKEN"

    assert refresh(client, new_phone["refresh_token"]).status_code == 401
    assert refresh(client, laptop["refresh_token"]).status_code == 401
    # 다시 로그인하면 정상 이용 가능
    assert refresh(client, login(client)["refresh_token"]).status_code == 200


def test_reuse_only_affects_that_user(client):
    create_user(client, "victim")
    create_user(client, "bystander")
    victim = login(client, "victim")
    bystander = login(client, "bystander")
    refresh(client, victim["refresh_token"])
    refresh(client, victim["refresh_token"])
    assert refresh(client, bystander["refresh_token"]).status_code == 200


def test_expired_and_unknown_tokens(client, db):
    create_user(client)
    token = login(client)["refresh_token"]
    for row in db.query(RefreshToken):
        row.expires_at = datetime.now() - timedelta(days=365)
    db.commit()
    assert refresh(client, token).status_code == 401
    assert refresh(client, "made-up-token").status_code == 401


def test_login_cleans_up_expired_tokens(client, db):
    create_user(client)
    login(client)
    for row in db.query(RefreshToken):
        row.expires_at = datetime(2000, 1, 1)
    db.commit()
    login(client)
    assert db.query(RefreshToken).count() == 1


def test_logout(client):
    create_user(client)
    phone = login(client)
    laptop = login(client)
    assert client.post(LOGOUT, json={"refresh_token": phone["refresh_token"]}).status_code == 204
    assert refresh(client, phone["refresh_token"]).status_code == 401
    # 다른 기기는 그대로 로그인 상태
    assert refresh(client, laptop["refresh_token"]).status_code == 200
    # 같은 토큰으로 다시 로그아웃해도, 없는 토큰이어도 성공
    assert client.post(LOGOUT, json={"refresh_token": phone["refresh_token"]}).status_code == 204
    assert client.post(LOGOUT, json={"refresh_token": "unknown"}).status_code == 204


def test_logout_then_reusing_token_is_not_treated_as_theft(client):
    create_user(client)
    phone = login(client)
    laptop = login(client)
    client.post(LOGOUT, json={"refresh_token": phone["refresh_token"]})
    refresh(client, phone["refresh_token"])
    assert refresh(client, phone["refresh_token"]).status_code == 401
    # 로그아웃한 토큰은 유출로 보지 않으므로 다른 기기는 그대로 로그인 상태
    assert refresh(client, laptop["refresh_token"]).status_code == 200


def test_refresh_requires_token(client):
    res = client.post(REFRESH, json={})
    assert res.status_code == 422
    assert res.json()["errors"][0]["field"] == "refresh_token"
