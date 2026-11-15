import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from auth import get_connection


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def list_devices(organization_id: UUID):
    """Liste uniquement les ordinateurs de l'organisation."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, organization_id, hostname,
                       created_at, last_seen_at
                FROM devices
                WHERE organization_id = %s
                ORDER BY hostname ASC, id ASC
                """,
                (organization_id,),
            )
            return cur.fetchall()


def create_enrollment_token(
    organization_id: UUID,
    expires_in_minutes: int = 15,
):
    """Crée un code d'enrôlement utilisable une seule fois."""
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=expires_in_minutes
    )

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO device_enrollment_tokens (
                    organization_id,
                    token_hash,
                    expires_at
                )
                VALUES (%s, %s, %s)
                RETURNING id, expires_at
                """,
                (
                    organization_id,
                    _hash_token(raw_token),
                    expires_at,
                ),
            )
            result = cur.fetchone()

    return {
        "id": result["id"],
        "code": raw_token,
        "expires_at": result["expires_at"],
    }


def enroll_device(enrollment_code: str, hostname: str):
    """Consomme un code et attribue un jeton individuel au poste."""
    code_hash = _hash_token(enrollment_code)
    device_token = secrets.token_urlsafe(48)

    with get_connection() as conn:
        with conn.cursor() as cur:
            # Verrouillage : deux demandes simultanées ne peuvent
            # pas consommer le même code.
            cur.execute(
                """
                SELECT id, organization_id
                FROM device_enrollment_tokens
                WHERE token_hash = %s
                  AND used_at IS NULL
                  AND revoked_at IS NULL
                  AND expires_at > NOW()
                FOR UPDATE
                """,
                (code_hash,),
            )
            enrollment = cur.fetchone()

            if enrollment is None:
                return None

            organization_id = enrollment["organization_id"]

            # Réutilisation du poste existant si le hostname
            # est déjà enregistré dans cette organisation.
            cur.execute(
                """
                INSERT INTO devices (organization_id, hostname)
                VALUES (%s, %s)
                ON CONFLICT (organization_id, hostname)
                DO UPDATE SET hostname = EXCLUDED.hostname
                RETURNING id, organization_id, hostname,
                          created_at, last_seen_at
                """,
                (organization_id, hostname),
            )
            device = cur.fetchone()

            # Un seul credential actif par ordinateur.
            cur.execute(
                """
                INSERT INTO device_credentials (
                    device_id, token_hash
                )
                VALUES (%s, %s)
                ON CONFLICT (device_id)
                DO UPDATE SET
                    token_hash = EXCLUDED.token_hash,
                    created_at = NOW(),
                    revoked_at = NULL
                """,
                (device["id"], _hash_token(device_token)),
            )

            # Consommation du code dans la même transaction.
            cur.execute(
                """
                UPDATE device_enrollment_tokens
                SET used_at = NOW()
                WHERE id = %s
                  AND used_at IS NULL
                """,
                (enrollment["id"],),
            )

    return {
        "device": device,
        "device_token": device_token,
    }


def heartbeat_device(device_token: str):
    """Authentifie le poste et actualise sa dernière connexion."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE devices AS d
                SET last_seen_at = NOW()
                FROM device_credentials AS c
                WHERE c.device_id = d.id
                  AND c.token_hash = %s
                  AND c.revoked_at IS NULL
                RETURNING d.id, d.organization_id, d.hostname,
                          d.created_at, d.last_seen_at
                """,
                (_hash_token(device_token),),
            )
            return cur.fetchone()


def revoke_device_credential(
    organization_id: UUID,
    device_id: UUID,
):
    """Révoque le jeton d'un poste de la bonne organisation."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE device_credentials AS c
                SET revoked_at = NOW()
                FROM devices AS d
                WHERE c.device_id = d.id
                  AND d.organization_id = %s
                  AND d.id = %s
                  AND c.revoked_at IS NULL
                RETURNING c.device_id
                """,
                (organization_id, device_id),
            )
            return cur.fetchone() is not None


def list_device_messages(device_token: str):
    """Messages publiés destinés au poste authentifié."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    m.id,
                    m.title,
                    m.body,
                    m.priority,
                    m.published_at
                FROM device_credentials AS dc
                JOIN devices AS d
                  ON d.id = dc.device_id
                JOIN message_recipients AS mr
                  ON mr.device_id = d.id
                 AND mr.organization_id = d.organization_id
                JOIN messages AS m
                  ON m.id = mr.message_id
                 AND m.organization_id = mr.organization_id
                WHERE dc.token_hash = %s
                  AND dc.revoked_at IS NULL
                  AND m.status = 'published'
                ORDER BY m.published_at ASC, m.id ASC
                """,
                (_hash_token(device_token),),
            )
            messages = cur.fetchall()

            cur.execute(
                """
                SELECT 1
                FROM device_credentials
                WHERE token_hash = %s
                  AND revoked_at IS NULL
                """,
                (_hash_token(device_token),),
            )
            authenticated = cur.fetchone() is not None

    return messages if authenticated else None


def acknowledge_device_message(device_token: str, message_id: UUID):
    """Confirme la première réception d'une alerte par un appareil autorisé."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.id, d.organization_id
                FROM device_credentials AS dc
                JOIN devices AS d ON d.id = dc.device_id
                WHERE dc.token_hash = %s
                  AND dc.revoked_at IS NULL
                """,
                (_hash_token(device_token),),
            )
            device = cur.fetchone()

            if device is None:
                return "unauthorized", None

            cur.execute(
                """
                UPDATE message_recipients AS mr
                SET received_at = COALESCE(mr.received_at, NOW())
                FROM messages AS m
                WHERE mr.message_id = %s
                  AND mr.device_id = %s
                  AND mr.organization_id = %s
                  AND m.id = mr.message_id
                  AND m.organization_id = mr.organization_id
                  AND m.status = 'published'
                RETURNING mr.received_at
                """,
                (
                    message_id,
                    device["id"],
                    device["organization_id"],
                ),
            )
            receipt = cur.fetchone()

            if receipt is None:
                return "not_found", None

    return "ok", receipt["received_at"]


def acknowledge_device_message_displayed(device_token: str, message_id: UUID):
    """Confirme le premier affichage d'une alerte par un appareil autorisé."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.id, d.organization_id
                FROM device_credentials AS dc
                JOIN devices AS d ON d.id = dc.device_id
                WHERE dc.token_hash = %s
                  AND dc.revoked_at IS NULL
                """,
                (_hash_token(device_token),),
            )
            device = cur.fetchone()
            if device is None:
                return "unauthorized", None

            cur.execute(
                """
                UPDATE message_recipients AS mr
                SET displayed_at = COALESCE(mr.displayed_at, NOW()),
                    received_at = COALESCE(mr.received_at, NOW())
                FROM messages AS m
                WHERE mr.message_id = %s
                  AND mr.device_id = %s
                  AND mr.organization_id = %s
                  AND m.id = mr.message_id
                  AND m.organization_id = mr.organization_id
                  AND m.status = 'published'
                RETURNING mr.displayed_at
                """,
                (message_id, device["id"], device["organization_id"]),
            )
            receipt = cur.fetchone()
            if receipt is None:
                return "not_found", None

    return "ok", receipt["displayed_at"]
