import sys
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main


ORG_ID = uuid4()
USER_ID = uuid4()
MESSAGE_ID = uuid4()
GROUP_ID = uuid4()

ADMIN = {
    "id": USER_ID,
    "organization_id": ORG_ID,
    "role": "admin",
    "email": "admin@example.com",
}


@pytest.fixture
def client():
    main.app.dependency_overrides[main.current_auth] = lambda: ADMIN
    main.app.dependency_overrides[main.require_admin] = lambda: ADMIN

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_configure_group_targets(client, monkeypatch):
    def fake_configure(**kwargs):
        assert kwargs["organization_id"] == ORG_ID
        assert kwargs["message_id"] == MESSAGE_ID
        assert kwargs["target_type"] == "groups"
        assert kwargs["target_ids"] == [GROUP_ID]
        return "updated"

    monkeypatch.setattr(main, "configure_message_targets", fake_configure)

    response = client.put(
        f"/messages/{MESSAGE_ID}/targets",
        json={
            "target_type": "groups",
            "target_ids": [str(GROUP_ID)],
        },
    )

    assert response.status_code == 200
    assert response.json() == {"status": "updated"}


def test_configure_all_targets(client, monkeypatch):
    def fake_configure(**kwargs):
        assert kwargs["target_type"] == "all"
        assert kwargs["target_ids"] == []
        return "updated"

    monkeypatch.setattr(main, "configure_message_targets", fake_configure)

    response = client.put(
        f"/messages/{MESSAGE_ID}/targets",
        json={"target_type": "all"},
    )

    assert response.status_code == 200


def test_configure_requires_admin(client):
    main.app.dependency_overrides[main.require_admin] = (
        lambda: (_ for _ in ()).throw(
            main.HTTPException(status_code=403)
        )
    )

    response = client.put(
        f"/messages/{MESSAGE_ID}/targets",
        json={"target_type": "all"},
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "result,expected_status",
    [
        ("not_found", 404),
        ("conflict", 409),
        ("invalid_type", 422),
        ("invalid_targets", 422),
        ("duplicate_targets", 422),
    ],
)
def test_configure_errors(client, monkeypatch, result, expected_status):
    monkeypatch.setattr(
        main,
        "configure_message_targets",
        lambda **kwargs: result,
    )

    response = client.put(
        f"/messages/{MESSAGE_ID}/targets",
        json={"target_type": "groups", "target_ids": [str(GROUP_ID)]},
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    "payload",
    [
        {"target_type": "unknown"},
        {"target_type": "groups", "target_ids": ["invalid-uuid"]},
        {"target_type": "devices", "target_ids": None},
    ],
)
def test_invalid_payload(client, payload):
    response = client.put(
        f"/messages/{MESSAGE_ID}/targets",
        json=payload,
    )

    assert response.status_code == 422
