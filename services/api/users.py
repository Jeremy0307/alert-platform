from uuid import UUID

import psycopg
from psycopg.errors import UniqueViolation

from auth import get_connection, normalize_email, password_hasher


def get_organization(organization_id: UUID):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, created_at
                FROM organizations
                WHERE id = %s
                """,
                (organization_id,),
            )
            return cur.fetchone()


def list_users(organization_id: UUID):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, organization_id, email, role,
                       is_active, created_at
                FROM users
                WHERE organization_id = %s
                ORDER BY created_at, id
                """,
                (organization_id,),
            )
            return cur.fetchall()


def create_user(organization_id, email, password, role):
    normalized_email = normalize_email(email)
    hashed_password = password_hasher.hash(password)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (
                    organization_id, email, password_hash, role
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id, organization_id, email, role,
                          is_active, created_at
                """,
                (organization_id, normalized_email, hashed_password, role),
            )
            return cur.fetchone()


def update_user(organization_id, user_id, role=None, is_active=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            # Verrouiller l'organisation pour proteger le dernier owner.
            cur.execute(
                "SELECT id FROM organizations WHERE id = %s FOR UPDATE",
                (organization_id,),
            )

            cur.execute(
                """
                SELECT id, role, is_active
                FROM users
                WHERE organization_id = %s AND id = %s
                FOR UPDATE
                """,
                (organization_id, user_id),
            )
            existing = cur.fetchone()

            if existing is None:
                return None

            next_role = role if role is not None else existing["role"]
            next_active = (
                is_active if is_active is not None
                else existing["is_active"]
            )

            removing_owner = (
                existing["role"] == "owner"
                and existing["is_active"]
                and (next_role != "owner" or not next_active)
            )

            if removing_owner:
                cur.execute(
                    """
                    SELECT COUNT(*) AS owner_count
                    FROM users
                    WHERE organization_id = %s
                      AND role = 'owner'
                      AND is_active = TRUE
                    """,
                    (organization_id,),
                )

                if cur.fetchone()["owner_count"] <= 1:
                    raise ValueError("Cannot remove the last active owner")

            cur.execute(
                """
                UPDATE users
                SET role = %s, is_active = %s
                WHERE organization_id = %s AND id = %s
                RETURNING id, organization_id, email, role,
                          is_active, created_at
                """,
                (next_role, next_active, organization_id, user_id),
            )
            updated = cur.fetchone()

            # Revoquer les sessions si le role change ou si le compte
            # est desactive.
            if not next_active or next_role != existing["role"]:
                cur.execute(
                    """
                    UPDATE user_sessions
                    SET revoked_at = NOW()
                    WHERE user_id = %s
                      AND revoked_at IS NULL
                    """,
                    (user_id,),
                )

            return updated
