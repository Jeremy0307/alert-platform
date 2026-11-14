import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main
from fastapi.testclient import TestClient

client = TestClient(main.app)

USER_ID = uuid4()
ORG_ID = uuid4()

TEST_USER = {
    "id": USER_ID,
    "organization_id": ORG_ID,
    "email": "admin@example.com",
    "role": "owner",
    "is_active": True,
}


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_success(monkeypatch):
    monkeypatch.setattr(
        main,
        "authenticate",
        lambda email, password: TEST_USER
        if email == "admin@example.com" and password == "correct-password"
        else None,
    )

    monkeypatch.setattr(
        main,
        "create_session",
        lambda user_id: ("test-token", "2026-12-01T12:00:00Z"),
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "admin@example.com",
            "password": "correct-password",
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"] == "test-token"
    assert response.json()["token_type"] == "bearer"


def test_login_invalid_password(monkeypatch):
    monkeypatch.setattr(
        main,
        "authenticate",
        lambda email, password: None,
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "admin@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_me_without_token():
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_with_valid_token(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_session_user",
        lambda token: TEST_USER if token == "valid-token" else None,
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer valid-token"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "admin@example.com"
    assert response.json()["organization_id"] == str(ORG_ID)


def test_me_with_invalid_token(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_session_user",
        lambda token: None,
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_logout(monkeypatch):
    revoked = []

    monkeypatch.setattr(
        main,
        "get_session_user",
        lambda token: TEST_USER,
    )

    monkeypatch.setattr(
        main,
        "revoke_session",
        lambda token: revoked.append(token),
    )

    response = client.post(
        "/auth/logout",
        headers={"Authorization": "Bearer valid-token"},
    )

    assert response.status_code == 204
    assert revoked == ["valid-token"]
