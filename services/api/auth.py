import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError, VerifyMismatchError
from psycopg.rows import dict_row

password_hasher = PasswordHasher()
SESSION_DURATION = timedelta(hours=12)
DUMMY_HASH = password_hasher.hash("dummy-password-for-timing")


def normalize_email(email: str) -> str:
    from email_validator import validate_email

    return validate_email(
        email.strip(),
        check_deliverability=False,
    ).normalized.lower()


def get_connection():
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        row_factory=dict_row,
    )


def authenticate(email: str, password: str):
    email = normalize_email(email)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, organization_id, email, password_hash,
                       role, is_active
                FROM users
                WHERE email = %s
                """,
                (email,),
            )
            users = cursor.fetchall()

    # Une adresse peut appartenir à plusieurs organisations.
    # Sans identifiant d'organisation, on refuse cette ambiguïté.
    if len(users) != 1:
        try:
            password_hasher.verify(DUMMY_HASH, password)
        except VerifyMismatchError:
            pass
        return None

    user = users[0]

    if not user["is_active"]:
        return None

    try:
        password_hasher.verify(user["password_hash"], password)
    except (VerificationError, InvalidHashError):
        return None

    return user


def create_session(user_id):
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires_at = datetime.now(timezone.utc) + SESSION_DURATION

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO user_sessions
                    (user_id, token_hash, expires_at)
                VALUES (%s, %s, %s)
                """,
                (user_id, token_hash, expires_at),
            )

    return token, expires_at


def get_session_user(token: str):
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT u.id, u.organization_id, u.email,
                       u.role, u.is_active
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = %s
                  AND s.revoked_at IS NULL
                  AND s.expires_at > NOW()
                  AND u.is_active = TRUE
                """,
                (token_hash,),
            )
            return cursor.fetchone()


def revoke_session(token: str):
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE user_sessions
                SET revoked_at = NOW()
                WHERE token_hash = %s
                  AND revoked_at IS NULL
                """,
                (token_hash,),
            )

