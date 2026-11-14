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

            if published is not None:
                return "published", published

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
