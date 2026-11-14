import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main


ORG_ID = uuid4()
USER_ID = uuid4()
MESSAGE_ID = uuid4()

ADMIN = {
    "id": USER_ID,
    "organization_id": ORG_ID,
    "role": "admin",
    "email": "admin@example.com",
}

VIEWER = {
    **ADMIN,
    "role": "viewer",
}


def make_message(status="draft"):
    now = datetime.now(timezone.utc)
    return {
        "id": MESSAGE_ID,
        "organization_id": ORG_ID,
        "title": "Maintenance informatique",
        "body": "Une intervention est prevue.",
        "priority": "important",
        "status": status,
        "created_at": now,
        "published_at": now if status == "published" else None,
        "created_by": USER_ID,
    }


@pytest.fixture
def client():
    main.app.dependency_overrides[main.current_auth] = lambda: ADMIN
    main.app.dependency_overrides[main.require_admin] = lambda: ADMIN

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_create_draft(client, monkeypatch):
    def fake_create(**kwargs):
        assert kwargs["organization_id"] == ORG_ID
        assert kwargs["created_by"] == USER_ID
        assert kwargs["priority"] == "important"
        return make_message()

    monkeypatch.setattr(main, "create_message", fake_create)

    response = client.post(
        "/messages",
        json={
            "title": "Maintenance informatique",
            "body": "Une intervention est prevue.",
            "priority": "important",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "draft"
    assert response.json()["published_at"] is None


def test_invalid_priority(client):
    response = client.post(
        "/messages",
        json={
            "title": "Test",
            "body": "Contenu",
            "priority": "critical",
        },
    )

    assert response.status_code == 422


def test_create_requires_admin(client):
    main.app.dependency_overrides[main.require_admin] = (
        lambda: (_ for _ in ()).throw(
            main.HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )
        )
    )

    response = client.post(
        "/messages",
        json={"title": "Test", "body": "Contenu"},
    )

    assert response.status_code == 403


def test_list_messages(client, monkeypatch):
    def fake_list(organization_id):
        assert organization_id == ORG_ID
        return [make_message()]

    monkeypatch.setattr(main, "list_messages", fake_list)

    response = client.get("/messages")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_message_not_found(client, monkeypatch):
    def fake_get(organization_id, message_id):
        assert organization_id == ORG_ID
        return None

    monkeypatch.setattr(main, "get_message", fake_get)

    response = client.get(f"/messages/{MESSAGE_ID}")

    assert response.status_code == 404


def test_update_draft(client, monkeypatch):
    def fake_update(**kwargs):
        assert kwargs["organization_id"] == ORG_ID
        assert kwargs["message_id"] == MESSAGE_ID
        assert kwargs["title"] == "Nouveau titre"
        message = make_message()
        message["title"] = "Nouveau titre"
        return "updated", message

    monkeypatch.setattr(main, "update_message", fake_update)

    response = client.patch(
        f"/messages/{MESSAGE_ID}",
        json={"title": "Nouveau titre"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Nouveau titre"


def test_empty_update_rejected(client):
    response = client.patch(
        f"/messages/{MESSAGE_ID}",
        json={},
    )

    assert response.status_code == 422


def test_null_update_rejected(client):
    response = client.patch(
        f"/messages/{MESSAGE_ID}",
        json={"title": None},
    )

    assert response.status_code == 422


def test_publish_message(client, monkeypatch):
    def fake_publish(organization_id, message_id):
        assert organization_id == ORG_ID
        assert message_id == MESSAGE_ID
        return "published", make_message("published")

    monkeypatch.setattr(main, "publish_message", fake_publish)

    response = client.post(f"/messages/{MESSAGE_ID}/publish")

    assert response.status_code == 200
    assert response.json()["status"] == "published"
    assert response.json()["published_at"] is not None


def test_double_publication_rejected(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "publish_message",
        lambda organization_id, message_id: ("conflict", None),
    )

    response = client.post(f"/messages/{MESSAGE_ID}/publish")

    assert response.status_code == 409


def test_published_message_cannot_be_modified(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "update_message",
        lambda **kwargs: ("conflict", None),
    )

    response = client.patch(
        f"/messages/{MESSAGE_ID}",
        json={"title": "Modification interdite"},
    )

    assert response.status_code == 409


def test_unauthenticated_list_rejected(client):
    main.app.dependency_overrides.pop(main.current_auth)

    response = client.get("/messages")

    assert response.status_code == 401
