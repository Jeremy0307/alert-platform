from uuid import UUID

from auth import get_connection


MESSAGE_COLUMNS = """
    id, organization_id, title, body, priority,
    status, created_at, published_at, created_by
"""


def create_message(
    organization_id: UUID,
    created_by: UUID,
    title: str,
    body: str,
    priority: str,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO messages (
                    organization_id, created_by,
                    title, body, priority, status
                )
                VALUES (%s, %s, %s, %s, %s, 'draft')
                RETURNING {MESSAGE_COLUMNS}
                """,
                (organization_id, created_by, title, body, priority),
            )
            return cur.fetchone()


def list_messages(organization_id: UUID):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT {MESSAGE_COLUMNS}
                FROM messages
                WHERE organization_id = %s
                ORDER BY created_at DESC, id DESC
                """,
                (organization_id,),
            )
            return cur.fetchall()


def get_message(organization_id: UUID, message_id: UUID):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT {MESSAGE_COLUMNS}
                FROM messages
                WHERE organization_id = %s
                  AND id = %s
                """,
                (organization_id, message_id),
            )
            return cur.fetchone()


def update_message(
    organization_id: UUID,
    message_id: UUID,
    title: str | None,
    body: str | None,
    priority: str | None,
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE messages
                SET title = COALESCE(%s, title),
                    body = COALESCE(%s, body),
                    priority = COALESCE(%s, priority)
                WHERE organization_id = %s
                  AND id = %s
                  AND status = 'draft'
                RETURNING {MESSAGE_COLUMNS}
                """,
                (title, body, priority, organization_id, message_id),
            )
            updated = cur.fetchone()

            if updated is not None:
                return "updated", updated

            cur.execute(
                """
                SELECT status
                FROM messages
                WHERE organization_id = %s AND id = %s
                """,
                (organization_id, message_id),
            )
            existing = cur.fetchone()

            if existing is None:
                return "not_found", None

            return "conflict", None


def publish_message(organization_id: UUID, message_id: UUID):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT status, target_type
                FROM messages
                WHERE organization_id = %s
                  AND id = %s
                FOR UPDATE
                """,
                (organization_id, message_id),
            )

            message = cur.fetchone()

            if message is None:
                return "not_found", None

            if message["status"] != "draft":
                return "conflict", None

            target_type = message["target_type"]

            if target_type == "all":
                recipients_query = """
                    SELECT id
                    FROM devices
                    WHERE organization_id = %s
                """
                params = (organization_id,)

            elif target_type == "groups":
                # Verrouiller les groupes dans un ordre stable.
                # Les ajouts/retraits de membres verrouillent aussi
                # leur groupe avant de modifier les associations.
                cur.execute(
                    """
                    SELECT g.id
                    FROM device_groups AS g
                    JOIN message_targets AS mt
                      ON mt.organization_id = g.organization_id
                     AND mt.group_id = g.id
                    WHERE mt.organization_id = %s
                      AND mt.message_id = %s
                    ORDER BY g.id
                    FOR UPDATE OF g
                    """,
                    (organization_id, message_id),
                )
                locked_groups = cur.fetchall()

                if not locked_groups:
                    return "invalid_targets", None

                recipients_query = """
                    SELECT DISTINCT gm.device_id AS id
                    FROM device_group_members AS gm
                    JOIN message_targets AS mt
                      ON mt.organization_id = gm.organization_id
                     AND mt.group_id = gm.group_id
                    WHERE mt.organization_id = %s
                      AND mt.message_id = %s
                """
                params = (organization_id, message_id)

            elif target_type == "devices":
                cur.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM message_targets
                    WHERE organization_id = %s
                      AND message_id = %s
                      AND device_id IS NOT NULL
                    """,
                    (organization_id, message_id),
                )

                if cur.fetchone()["total"] == 0:
                    return "invalid_targets", None

                recipients_query = """
                    SELECT DISTINCT mt.device_id AS id
                    FROM message_targets AS mt
                    WHERE mt.organization_id = %s
                      AND mt.message_id = %s
                      AND mt.device_id IS NOT NULL
                """
                params = (organization_id, message_id)

            else:
                return "invalid_target_type", None

            cur.execute(
                f"""
                INSERT INTO message_recipients (
                    organization_id,
                    message_id,
                    device_id
                )
                SELECT %s, %s, recipients.id
                FROM ({recipients_query}) AS recipients
                ON CONFLICT (message_id, device_id) DO NOTHING
                """,
                (organization_id, message_id, *params),
            )

            cur.execute(
                f"""
                UPDATE messages
                SET status = 'published',
                    published_at = NOW()
                WHERE organization_id = %s
                  AND id = %s
                  AND status = 'draft'
                RETURNING {MESSAGE_COLUMNS}
                """,
                (organization_id, message_id),
            )

            published = cur.fetchone()

            if published is None:
                raise RuntimeError("Message publication failed")

            return "published", published


def list_message_receipts(organization_id: UUID, message_id: UUID):
    """Retourne les accusés d'une alerte de l'organisation."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id
                FROM messages
                WHERE id = %s
                  AND organization_id = %s
                """,
                (message_id, organization_id),
            )

            if cur.fetchone() is None:
                return None

            cur.execute(
                """
                SELECT
                    d.id AS device_id,
                    d.hostname,
                    mr.received_at,
                    mr.displayed_at
                FROM message_recipients AS mr
                JOIN devices AS d
                  ON d.id = mr.device_id
                 AND d.organization_id = mr.organization_id
                WHERE mr.message_id = %s
                  AND mr.organization_id = %s
                ORDER BY d.hostname, d.id
                """,
                (message_id, organization_id),
            )

            return cur.fetchall()
