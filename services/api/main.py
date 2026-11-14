import os
from datetime import datetime
from typing import Annotated

import psycopg
from email_validator import EmailNotValidError
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from auth import (
    authenticate,
    create_session,
    get_session_user,
    revoke_session,
)

app = FastAPI(
    title="Alert Platform API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
)

bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=1024)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class UserResponse(BaseModel):
    id: str
    organization_id: str
    email: str
    role: str


def current_auth(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    user = get_session_user(credentials.credentials)

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session")

    return user


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "alert-platform-api",
        "version": "0.1.0",
    }


@app.get("/health/db")
def database_health():
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()

    return {
        "status": "ok" if result == (1,) else "error",
        "database": "postgresql",
    }


@app.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    try:
        user = authenticate(payload.email, payload.password)
    except EmailNotValidError:
        user = None

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    token, expires_at = create_session(user["id"])

    return LoginResponse(
        access_token=token,
        expires_at=expires_at,
    )


@app.get("/auth/me", response_model=UserResponse)
def me(user=Depends(current_auth)):
    return UserResponse(
        id=str(user["id"]),
        organization_id=str(user["organization_id"]),
        email=user["email"],
        role=user["role"],
    )


@app.post("/auth/logout", status_code=204)
def logout(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
    user=Depends(current_auth),
):
    revoke_session(credentials.credentials)
    return None
