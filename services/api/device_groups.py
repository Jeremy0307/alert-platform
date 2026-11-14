from uuid import UUID

from auth import get_connection


GROUP_COLUMNS = """
    id, organization_id, name, created_at
"""


def create_device_group(
    organization_id: UUID,
    name: str,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO device_groups (
                    organization_id, name
                )
                VALUES (%s, %s)
                RETURNING {GROUP_COLUMNS}
                """,
                (organization_id, name),
            )
            return cur.fetchone()


def list_device_groups(organization_id: UUID):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT {GROUP_COLUMNS}
                FROM device_groups
                WHERE organization_id = %s
                ORDER BY name ASC, id ASC
                """,
                (organization_id,),
            )
            return cur.fetchall()


def get_device_group(
    organization_id: UUID,
    group_id: UUID,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT {GROUP_COLUMNS}
                FROM device_groups
                WHERE organization_id = %s
                  AND id = %s
                """,
                (organization_id, group_id),
            )
            return cur.fetchone()


def list_group_devices(
    organization_id: UUID,
    group_id: UUID,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.id, d.organization_id, d.hostname,
                       d.created_at, d.last_seen_at
                FROM devices AS d
                JOIN device_group_members AS gm
                  ON gm.device_id = d.id
                 AND gm.organization_id = d.organization_id
                WHERE gm.organization_id = %s
                  AND gm.group_id = %s
                ORDER BY d.hostname ASC, d.id ASC
                """,
                (organization_id, group_id),
            )
            return cur.fetchall()


def add_group_device(
    organization_id: UUID,
    group_id: UUID,
    device_id: UUID,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id
                FROM device_groups
                WHERE organization_id = %s AND id = %s
                FOR UPDATE
                """,
                (organization_id, group_id),
            )
            if cur.fetchone() is None:
                return "group_not_found"

            cur.execute(
                """
                SELECT id
                FROM devices
                WHERE organization_id = %s AND id = %s
                """,
                (organization_id, device_id),
            )
            if cur.fetchone() is None:
                return "device_not_found"

            cur.execute(
                """
                INSERT INTO device_group_members (
                    organization_id, group_id, device_id
                )
                VALUES (%s, %s, %s)
                ON CONFLICT (group_id, device_id) DO NOTHING
                RETURNING device_id
                """,
                (organization_id, group_id, device_id),
            )
            if cur.fetchone() is None:
                return "already_member"

            return "added"


def remove_group_device(
    organization_id: UUID,
    group_id: UUID,
    device_id: UUID,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id
                FROM device_groups
                WHERE organization_id = %s AND id = %s
                FOR UPDATE
                """,
                (organization_id, group_id),
            )
            if cur.fetchone() is None:
                return "group_not_found"

            cur.execute(
                """
                DELETE FROM device_group_members
                WHERE organization_id = %s
                  AND group_id = %s
                  AND device_id = %s
                RETURNING device_id
                """,
                (organization_id, group_id, device_id),
            )
            if cur.fetchone() is None:
                return "not_member"

            return "removed"
