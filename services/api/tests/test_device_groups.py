import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main


ORG_ID = uuid4()
OTHER_ORG_ID = uuid4()
USER_ID = uuid4()
GROUP_ID = uuid4()

ADMIN = {
    "id": USER_ID,
    "organization_id": ORG_ID,
    "role": "admin",
    "email": "admin@example.com",
}


def make_group():
    return {
        "id": GROUP_ID,
        "organization_id": ORG_ID,
        "name": "Atelier",
        "created_at": datetime.now(timezone.utc),
    }


@pytest.fixture
def client():
    main.app.dependency_overrides[main.current_auth] = lambda: ADMIN
    main.app.dependency_overrides[main.require_admin] = lambda: ADMIN

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_create_group(client, monkeypatch):
    def fake_create(**kwargs):
        assert kwargs["organization_id"] == ORG_ID
        assert kwargs["name"] == "Atelier"
        return make_group()

    monkeypatch.setattr(main, "create_device_group", fake_create)

    response = client.post(
        "/device-groups",
        json={"name": "Atelier"},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Atelier"
    assert response.json()["organization_id"] == str(ORG_ID)


def test_create_group_requires_admin(client):
    main.app.dependency_overrides[main.require_admin] = (
        lambda: (_ for _ in ()).throw(
            main.HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )
        )
    )

    response = client.post(
        "/device-groups",
        json={"name": "Atelier"},
    )

    assert response.status_code == 403


@pytest.mark.parametrize("name", ["", "A" * 201])
def test_invalid_group_name(client, name):
    response = client.post(
        "/device-groups",
        json={"name": name},
    )

    assert response.status_code == 422


def test_duplicate_group_returns_conflict(client, monkeypatch):
    def fake_create(**kwargs):
        raise UniqueViolation("duplicate group")

    monkeypatch.setattr(main, "create_device_group", fake_create)

    response = client.post(
        "/device-groups",
        json={"name": "Atelier"},
    )

    assert response.status_code == 409


def test_list_groups_is_scoped_to_organization(client, monkeypatch):
    def fake_list(organization_id):
        assert organization_id == ORG_ID
        return [make_group()]

    monkeypatch.setattr(main, "list_device_groups", fake_list)

    response = client.get("/device-groups")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == str(GROUP_ID)


def test_get_group(client, monkeypatch):
    def fake_get(organization_id, group_id):
        assert organization_id == ORG_ID
        assert group_id == GROUP_ID
        return make_group()

    monkeypatch.setattr(main, "get_device_group", fake_get)

    response = client.get(f"/device-groups/{GROUP_ID}")

    assert response.status_code == 200
    assert response.json()["name"] == "Atelier"


def test_get_group_not_found(client, monkeypatch):
    def fake_get(organization_id, group_id):
        assert organization_id == ORG_ID
        return None

    monkeypatch.setattr(main, "get_device_group", fake_get)

    response = client.get(f"/device-groups/{GROUP_ID}")

    assert response.status_code == 404


def test_get_group_uses_authenticated_organization(client, monkeypatch):
    def fake_get(organization_id, group_id):
        assert organization_id == ORG_ID
        assert organization_id != OTHER_ORG_ID
        return None

    monkeypatch.setattr(main, "get_device_group", fake_get)

    response = client.get(f"/device-groups/{GROUP_ID}")

    assert response.status_code == 404


def test_list_groups_requires_authentication(client):
    main.app.dependency_overrides[main.current_auth] = (
        lambda: (_ for _ in ()).throw(
            main.HTTPException(
                status_code=401,
                detail="Authentication required",
            )
        )
    )

    response = client.get("/device-groups")

    assert response.status_code == 401


DEVICE_ID = uuid4()


def make_device():
    return {
        "id": DEVICE_ID,
        "organization_id": ORG_ID,
        "hostname": "PC-ATELIER-01",
        "created_at": datetime.now(timezone.utc),
        "last_seen_at": None,
    }


def test_add_device_to_group(client, monkeypatch):
    def fake_add(organization_id, group_id, device_id):
        assert organization_id == ORG_ID
        assert group_id == GROUP_ID
        assert device_id == DEVICE_ID
        return "added"

    monkeypatch.setattr(main, "add_group_device", fake_add)

    response = client.post(
        f"/device-groups/{GROUP_ID}/devices",
        json={"device_id": str(DEVICE_ID)},
    )

    assert response.status_code == 201
    assert response.json() == {"status": "added"}


def test_add_device_requires_admin(client):
    main.app.dependency_overrides[main.require_admin] = (
        lambda: (_ for _ in ()).throw(
            main.HTTPException(status_code=403)
        )
    )

    response = client.post(
        f"/device-groups/{GROUP_ID}/devices",
        json={"device_id": str(DEVICE_ID)},
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "result,expected_status",
    [
        ("group_not_found", 404),
        ("device_not_found", 404),
        ("already_member", 409),
    ],
)
def test_add_device_errors(client, monkeypatch, result, expected_status):
    monkeypatch.setattr(
        main,
        "add_group_device",
        lambda *args: result,
    )

    response = client.post(
        f"/device-groups/{GROUP_ID}/devices",
        json={"device_id": str(DEVICE_ID)},
    )

    assert response.status_code == expected_status


def test_list_group_devices(client, monkeypatch):
    def fake_group(organization_id, group_id):
        assert organization_id == ORG_ID
        return make_group()

    def fake_list(organization_id, group_id):
        assert organization_id == ORG_ID
        assert group_id == GROUP_ID
        return [make_device()]

    monkeypatch.setattr(main, "get_device_group", fake_group)
    monkeypatch.setattr(main, "list_group_devices", fake_list)

    response = client.get(f"/device-groups/{GROUP_ID}/devices")

    assert response.status_code == 200
    assert response.json()[0]["hostname"] == "PC-ATELIER-01"


def test_list_devices_group_not_found(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "get_device_group",
        lambda *args: None,
    )

    response = client.get(f"/device-groups/{GROUP_ID}/devices")

    assert response.status_code == 404


def test_remove_device_from_group(client, monkeypatch):
    def fake_remove(organization_id, group_id, device_id):
        assert organization_id == ORG_ID
        assert group_id == GROUP_ID
        assert device_id == DEVICE_ID
        return "removed"

    monkeypatch.setattr(main, "remove_group_device", fake_remove)

    response = client.delete(
        f"/device-groups/{GROUP_ID}/devices/{DEVICE_ID}"
    )

    assert response.status_code == 204


def test_remove_device_not_member(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "remove_group_device",
        lambda *args: "not_member",
    )

    response = client.delete(
        f"/device-groups/{GROUP_ID}/devices/{DEVICE_ID}"
    )

    assert response.status_code == 404


def test_remove_device_requires_admin(client):
    main.app.dependency_overrides[main.require_admin] = (
        lambda: (_ for _ in ()).throw(
            main.HTTPException(status_code=403)
        )
    )

    response = client.delete(
        f"/device-groups/{GROUP_ID}/devices/{DEVICE_ID}"
    )

    assert response.status_code == 403
