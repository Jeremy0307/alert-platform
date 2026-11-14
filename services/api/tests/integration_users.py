
import os
from uuid import uuid4

from auth import get_connection, password_hasher
from users import create_user, get_organization, list_users, update_user


def main():
    database_url = os.environ.get("DATABASE_URL", "")
    database_name = database_url.split("?")[0].rstrip("/").rsplit("/", 1)[-1]

    if database_name != "alert_platform_test":
        raise RuntimeError(
            "Integration tests require DATABASE_URL targeting alert_platform_test"
        )

    print("Database safety check: OK")

    suffix = uuid4().hex[:8]
    org_a_name = f"Integration A {suffix}"
    org_b_name = f"Integration B {suffix}"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO organizations (name)
                VALUES (%s)
                RETURNING id
                """,
                (org_a_name,),
            )
            org_a = cur.fetchone()["id"]

            cur.execute(
                """
                INSERT INTO organizations (name)
                VALUES (%s)
                RETURNING id
                """,
                (org_b_name,),
            )
            org_b = cur.fetchone()["id"]

    assert get_organization(org_a)["name"] == org_a_name
    assert get_organization(org_b)["name"] == org_b_name
    print("Organization creation: OK")

    owner_a = create_user(
        org_a,
        f"owner-a-{suffix}@example.com",
        "IntegrationPassword123!",
        "owner",
    )
    owner_b = create_user(
        org_b,
        f"owner-b-{suffix}@example.com",
        "IntegrationPassword123!",
        "owner",
    )
    viewer_a = create_user(
        org_a,
        f"viewer-a-{suffix}@example.com",
        "IntegrationPassword123!",
        "viewer",
    )

    assert owner_a["organization_id"] == org_a
    assert owner_b["organization_id"] == org_b
    assert viewer_a["organization_id"] == org_a
    print("User creation: OK")

    users_a = list_users(org_a)
    users_b = list_users(org_b)

    assert {u["id"] for u in users_a} == {
        owner_a["id"],
        viewer_a["id"],
    }
    assert {u["id"] for u in users_b} == {owner_b["id"]}
    print("Tenant isolation (list): OK")

    cross_tenant_update = update_user(
        org_a,
        owner_b["id"],
        is_active=False,
    )
    assert cross_tenant_update is None
    print("Tenant isolation (update): OK")

    try:
        update_user(org_a, owner_a["id"], is_active=False)
    except ValueError as exc:
        assert str(exc) == "Cannot remove the last active owner"
    else:
        raise AssertionError("Last owner protection failed")

    print("Last active owner protection: OK")

    updated_viewer = update_user(
        org_a,
        viewer_a["id"],
        role="admin",
    )
    assert updated_viewer["role"] == "admin"
    print("Role update: OK")

    print("ALL INTEGRATION TESTS PASSED")


if __name__ == "__main__":
    main()
