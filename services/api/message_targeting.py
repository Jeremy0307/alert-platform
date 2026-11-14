from uuid import UUID

from auth import get_connection


def configure_message_targets(
    organization_id: UUID,
    message_id: UUID,
    target_type: str,
    target_ids: list[UUID],
):
    if target_type not in ("all", "groups", "devices"):
        return "invalid_type"

    if target_type == "all":
        if target_ids:
            return "invalid_targets"
    elif not target_ids:
        return "invalid_targets"

    if len(target_ids) != len(set(target_ids)):
        return "duplicate_targets"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT status
                FROM messages
                WHERE organization_id = %s
                  AND id = %s
                FOR UPDATE
                """,
                (organization_id, message_id),
            )

            message = cur.fetchone()

            if message is None:
                return "not_found"

            if message["status"] != "draft":
                return "conflict"

            if target_type != "all":
                table = (
                    "device_groups"
                    if target_type == "groups"
                    else "devices"
                )

                cur.execute(
                    f"""
                    SELECT id
                    FROM {table}
                    WHERE organization_id = %s
                      AND id = ANY(%s::uuid[])
                    """,
                    (organization_id, target_ids),
                )

                found_ids = {row["id"] for row in cur.fetchall()}

                if found_ids != set(target_ids):
                    return "invalid_targets"

            cur.execute(
                """
                DELETE FROM message_targets
                WHERE organization_id = %s
                  AND message_id = %s
                """,
                (organization_id, message_id),
            )

            if target_type != "all":
                column = (
                    "group_id"
                    if target_type == "groups"
                    else "device_id"
                )

                for target_id in target_ids:
                    cur.execute(
                        f"""
                        INSERT INTO message_targets (
                            organization_id,
                            message_id,
                            {column}
                        )
                        VALUES (%s, %s, %s)
                        """,
                        (organization_id, message_id, target_id),
                    )

            cur.execute(
                """
                UPDATE messages
                SET target_type = %s
                WHERE organization_id = %s
                  AND id = %s
                """,
                (target_type, organization_id, message_id),
            )

            return "updated"
