import argparse
import getpass
import os
import sys

import psycopg
from argon2 import PasswordHasher
from email_validator import EmailNotValidError, validate_email

hasher = PasswordHasher()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--organization", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    organization = args.organization.strip()

    if not organization or len(organization) > 200:
        parser.error("Organization name must contain 1 to 200 characters")

    try:
        email = validate_email(
            args.email.strip(),
            check_deliverability=False,
        ).normalized.lower()
    except EmailNotValidError as exc:
        parser.error(f"Invalid email: {exc}")

    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")

    if password != confirmation:
        sys.exit("Passwords do not match")

    if len(password) < 12:
        sys.exit("Password must contain at least 12 characters")

    password_hash = hasher.hash(password)

    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM organizations WHERE name = %s",
                (organization,),
            )

            if cursor.fetchone() is not None:
                raise ValueError("Organization already exists")

            cursor.execute(
                """
                INSERT INTO organizations (name)
                VALUES (%s)
                RETURNING id
                """,
                (organization,),
            )
            organization_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO users (
                    organization_id,
                    email,
                    password_hash,
                    role
                )
                VALUES (%s, %s, %s, 'owner')
                RETURNING id
                """,
                (organization_id, email, password_hash),
            )
            user_id = cursor.fetchone()[0]

    print("Organization and owner created successfully")
    print(f"Organization ID: {organization_id}")
    print(f"User ID: {user_id}")


if __name__ == "__main__":
    main()

