import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main
import pytest
from fastapi.testclient import TestClient

client = TestClient(main.app)

ORG_A = uuid4()
ORG_B = uuid4()
OWNER_ID = uuid4()
ADMIN_ID = uuid4()
VIEWER_ID = uuid4()
OTHER_USER_ID = uuid4()

NOW = datetime.now(timezone.utc)


def make_user(user_id, organization_id, role):
    return {
        "id": user_id,
        "organization_id": organization_id,
        "email": f"{role}-{user_id}@example.com",
        "role": role,
        "is_active": True,
        "created_at": NOW,
    }


OWNER = make_user(OWNER_ID, ORG_A, "owner")
ADMIN = make_user(ADMIN_ID, ORG_A, "admin")
VIEWER = make_user(VIEWER_ID, ORG_A, "viewer")
OTHER_USER = make_user(OTHER_USER_ID, ORG_B, "viewer")


@pytest.mark.parametrize(
    "user,expected",
    [
        (OWNER, 200),
        (ADMIN, 200),
        (VIEWER, 403),
    ],
)
def test_list_users_permissions(monkeypatch, user, expected):
    monkeypatch.setattr(main, "get_session_user", lambda token: user)

    def fake_list_users(organization_id):
        assert organization_id == ORG_A
        return [OWNER, ADMIN, VIEWER]

    monkeypatch.setattr(main, "list_users", fake_list_users)

    response = client.get(
        "/users",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == expected


@pytest.mark.parametrize(
    "user,expected",
    [
        (OWNER, 201),
        (ADMIN, 201),
        (VIEWER, 403),
    ],
)
def test_create_user_permissions(monkeypatch, user, expected):
    monkeypatch.setattr(main, "get_session_user", lambda token: user)

    def fake_create_user(organization_id, email, password, role):
        assert organization_id == ORG_A
        return {
            **make_user(uuid4(), ORG_A, role),
            "email": email,
        }

    monkeypatch.setattr(main, "create_user", fake_create_user)

    response = client.post(
        "/users",
        headers={"Authorization": "Bearer test-token"},
        json={
            "email": "new@example.com",
            "password": "SecurePassword123!",
            "role": "viewer",
        },
    )

    assert response.status_code == expected


@pytest.mark.parametrize(
    "user,expected",
    [
        (OWNER, 200),
        (ADMIN, 403),
        (VIEWER, 403),
    ],
)
def test_update_user_permissions(monkeypatch, user, expected):
    monkeypatch.setattr(main, "get_session_user", lambda token: user)

    def fake_update_user(organization_id, user_id, **kwargs):
        assert organization_id == ORG_A
        assert user_id == VIEWER_ID
        return {**VIEWER, "role": "admin"}

    monkeypatch.setattr(main, "update_user", fake_update_user)

    response = client.patch(
        f"/users/{VIEWER_ID}",
        headers={"Authorization": "Bearer test-token"},
        json={"role": "admin"},
    )

    assert response.status_code == expected


def test_cannot_remove_own_owner_access(monkeypatch):
    monkeypatch.setattr(main, "get_session_user", lambda token: OWNER)

    response = client.patch(
        f"/users/{OWNER_ID}",
        headers={"Authorization": "Bearer test-token"},
        json={"is_active": False},
    )

    assert response.status_code == 403


def test_cannot_create_owner_directly(monkeypatch):
    monkeypatch.setattr(main, "get_session_user", lambda token: OWNER)

    response = client.post(
        "/users",
        headers={"Authorization": "Bearer test-token"},
        json={
            "email": "owner2@example.com",
            "password": "SecurePassword123!",
            "role": "owner",
        },
    )

    assert response.status_code == 422


def test_other_organization_user_not_found(monkeypatch):
    monkeypatch.setattr(main, "get_session_user", lambda token: OWNER)

    def fake_update_user(organization_id, user_id, **kwargs):
        assert organization_id == ORG_A
        assert user_id == OTHER_USER_ID
        return None

    monkeypatch.setattr(main, "update_user", fake_update_user)

    response = client.patch(
        f"/users/{OTHER_USER_ID}",
        headers={"Authorization": "Bearer test-token"},
        json={"is_active": False},
    )

    assert response.status_code == 404


def test_organization_is_taken_from_session(monkeypatch):
    monkeypatch.setattr(main, "get_session_user", lambda token: OWNER)

    def fake_get_organization(organization_id):
        assert organization_id == ORG_A
        return {
            "id": ORG_A,
            "name": "Company A",
            "created_at": NOW,
        }

    monkeypatch.setattr(main, "get_organization", fake_get_organization)

    response = client.get(
        "/organizations/me",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(ORG_A)


def test_last_owner_conflict(monkeypatch):
    monkeypatch.setattr(main, "get_session_user", lambda token: OWNER)

    def fake_update_user(*args, **kwargs):
        raise ValueError("Cannot remove the last active owner")

    monkeypatch.setattr(main, "update_user", fake_update_user)

    response = client.patch(
        f"/users/{uuid4()}",
        headers={"Authorization": "Bearer test-token"},
        json={"role": "viewer"},
    )

    assert response.status_code == 409
