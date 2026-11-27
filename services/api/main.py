
import os
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

import psycopg
from email_validator import EmailNotValidError
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, EmailStr, Field

from auth import (
    authenticate,
    create_session,
    get_session_user,
    revoke_session,
)
from users import (
    create_user,
    get_organization,
    list_users,
    update_user,
)


from devices import acknowledge_device_message, acknowledge_device_message_displayed

from messages import list_message_receipts

app = FastAPI(
    title="Alert Platform API",
    summary="API de gestion et de diffusion des alertes internes",
    description=(
        "## Présentation\n\n"
        "Alert Platform permet aux organisations de diffuser des alertes "
        "vers leurs postes Windows et de suivre leur réception.\n\n"
        "## Fonctionnalités\n\n"
        "- Gestion des organisations et des utilisateurs\n"
        "- Authentification et contrôle des accès\n"
        "- Enrôlement et gestion des appareils Windows\n"
        "- Création et diffusion des messages\n"
        "- Ciblage des appareils et des groupes\n"
        "- Suivi des accusés de réception et d'affichage\n\n"
        "## Sécurité\n\n"
        "Les opérations protégées nécessitent une authentification. "
        "Les ressources sont isolées par organisation."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

bearer = HTTPBearer(
    auto_error=False,
    scheme_name="UserBearerAuth",
    description=(
        "Pour les utilisateurs : utiliser le jeton access_token "
        "obtenu via POST /auth/login. "
        "Saisir uniquement le jeton, sans le prefixe Bearer."
    ),
)


device_bearer = HTTPBearer(
    auto_error=False,
    scheme_name="DeviceBearerAuth",
    description="Jeton appareil obtenu lors de son enrolement, sans le prefixe Bearer.",
)


# ============================================================
# MODELS
# ============================================================

class LoginRequest(BaseModel):
    email: EmailStr = Field(
        description="Adresse e-mail de l'utilisateur",
        examples=["user@example.com"],
    )
    password: str = Field(
        min_length=1,
        max_length=1024,
        description="Mot de passe de l'utilisateur",
        examples=["ExamplePassword123!"],
    )


class LoginResponse(BaseModel):
    access_token: str = Field(
        description="Jeton de session utilisateur",
        examples=["example-access-token"],
    )
    token_type: str = Field(default="bearer", examples=["bearer"])
    expires_at: datetime = Field(
        description="Date d'expiration du jeton",
        examples=["2027-01-01T12:00:00Z"],
    )


class UserResponse(BaseModel):
    id: str
    organization_id: str
    email: str
    role: str


class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=1024)
    role: Literal["admin", "viewer"] = "viewer"


class UpdateUserRequest(BaseModel):
    role: Literal["owner", "admin", "viewer"] | None = None
    is_active: bool | None = None


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime


class ManagedUserResponse(BaseModel):
    id: UUID
    organization_id: UUID
    email: str
    role: str
    is_active: bool
    created_at: datetime


# ============================================================
# AUTHENTICATION / AUTHORIZATION
# ============================================================

def current_auth(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    user = get_session_user(credentials.credentials)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session",
        )

    return user


def require_admin(user=Depends(current_auth)):
    if user["role"] not in ("owner", "admin"):
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions",
        )

    return user


def require_owner(user=Depends(current_auth)):
    if user["role"] != "owner":
        raise HTTPException(
            status_code=403,
            detail="Owner permissions required",
        )

    return user


# ============================================================
# HEALTH
# ============================================================

@app.get("/health",
    tags=["Santé et supervision"],
)
def health():
    return {
        "status": "ok",
        "service": "alert-platform-api",
        "version": "0.1.0",
    }


@app.get("/health/db",
    tags=["Santé et supervision"],
)
def database_health():
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()

    return {
        "status": "ok" if result == (1,) else "error",
        "database": "postgresql",
    }


# ============================================================
# AUTH ROUTES
# ============================================================

@app.post(
    "/auth/login",
    response_model=LoginResponse,
    summary="Connexion utilisateur",
    description="Authentifie un utilisateur et retourne un jeton de session avec sa date d'expiration.",
    responses={401: {"description": "Identifiants invalides"}},
    tags=["Authentification"],
)
def login(payload: LoginRequest):
    try:
        user = authenticate(
            payload.email,
            payload.password,
        )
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


@app.get(
    "/auth/me",
    response_model=UserResponse,
    summary="Utilisateur connecte",
    responses={401: {"description": "Authentification requise, session invalide ou expiree"}},
    description="Retourne l'identifiant, l'organisation, l'adresse e-mail et le role de l'utilisateur authentifie.",
    tags=["Authentification"],
)
def me(user=Depends(current_auth)):
    return UserResponse(
        id=str(user["id"]),
        organization_id=str(user["organization_id"]),
        email=user["email"],
        role=user["role"],
    )


@app.post(
    "/auth/logout",
    status_code=204,
    summary="Deconnexion utilisateur",
    responses={401: {"description": "Authentification requise, session invalide ou expiree"}},
    description="Revoque le jeton de session courant. Retourne une reponse vide en cas de succes.",
    tags=["Authentification"],
)
def logout(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
    user=Depends(current_auth),
):
    revoke_session(credentials.credentials)
    return None


# ============================================================
# ORGANIZATION ROUTES
# ============================================================

@app.get(
    "/organizations/me",
    response_model=OrganizationResponse,
    tags=["Organisations"],
)
def organization_me(user=Depends(current_auth)):
    organization = get_organization(
        user["organization_id"],
    )

    if organization is None:
        raise HTTPException(
            status_code=404,
            detail="Organization not found",
        )

    return organization


# ============================================================
# USER ROUTES
# ============================================================

@app.get("/users/me", response_model=UserResponse,
    tags=["Utilisateurs"],
)
def users_me(user=Depends(current_auth)):
    return me(user)


@app.get(
    "/users",
    response_model=list[ManagedUserResponse],
    tags=["Utilisateurs"],
)
def users_list(user=Depends(require_admin)):
    return list_users(
        user["organization_id"],
    )


@app.post(
    "/users",
    response_model=ManagedUserResponse,
    status_code=201,
    tags=["Utilisateurs"],
)
def users_create(
    payload: CreateUserRequest,
    user=Depends(require_admin),
):
    try:
        return create_user(
            user["organization_id"],
            payload.email,
            payload.password,
            payload.role,
        )

    except UniqueViolation as exc:
        raise HTTPException(
            status_code=409,
            detail="User already exists",
        ) from exc


@app.patch(
    "/users/{user_id}",
    response_model=ManagedUserResponse,
    tags=["Utilisateurs"],
)
def users_update(
    user_id: UUID,
    payload: UpdateUserRequest,
    user=Depends(require_owner),
):
    # Empêcher un propriétaire de supprimer ses propres droits.
    if user_id == user["id"] and (
        payload.is_active is False
        or (
            payload.role is not None
            and payload.role != "owner"
        )
    ):
        raise HTTPException(
            status_code=403,
            detail="Cannot remove your own owner access",
        )

    try:
        updated = update_user(
            user["organization_id"],
            user_id,
            role=payload.role,
            is_active=payload.is_active,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    if updated is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return updated



# ============================================================
# DEVICE ROUTES
# ============================================================

from devices import (
    list_device_messages,
    list_devices,
    create_enrollment_token,
    enroll_device,
    heartbeat_device,
    revoke_device_credential,
)


class DeviceResponse(BaseModel):
    id: UUID
    organization_id: UUID
    hostname: str
    created_at: datetime
    last_seen_at: datetime | None


@app.get("/devices", response_model=list[DeviceResponse],
    tags=["Appareils Windows"],
)
def devices_list(user=Depends(require_admin)):
    return list_devices(user["organization_id"])


class CreateEnrollmentRequest(BaseModel):
    expires_in_minutes: int = Field(default=15, ge=5, le=60)


class EnrollmentResponse(BaseModel):
    id: UUID
    code: str
    expires_at: datetime


class EnrollDeviceRequest(BaseModel):
    enrollment_code: str = Field(min_length=20, max_length=200)
    hostname: str = Field(min_length=1, max_length=255)


class EnrollDeviceResponse(BaseModel):
    device_id: UUID
    organization_id: UUID
    hostname: str
    device_token: str
    token_type: str = "bearer"


@app.post(
    "/devices/enrollment-tokens",
    response_model=EnrollmentResponse,
    status_code=201,
    tags=["Appareils Windows"],
)
def devices_create_enrollment(
    payload: CreateEnrollmentRequest,
    user=Depends(require_admin),
):
    return create_enrollment_token(
        user["organization_id"],
        payload.expires_in_minutes,
    )


@app.post(
    "/devices/enroll",
    response_model=EnrollDeviceResponse,
    tags=["Appareils Windows"],
)
def devices_enroll(payload: EnrollDeviceRequest):
    hostname = payload.hostname.strip()

    if not hostname:
        raise HTTPException(
            status_code=400,
            detail="Invalid hostname",
        )

    result = enroll_device(
        payload.enrollment_code,
        hostname,
    )

    if result is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid, expired, revoked or already used enrollment code",
        )

    device = result["device"]

    return {
        "device_id": device["id"],
        "organization_id": device["organization_id"],
        "hostname": device["hostname"],
        "device_token": result["device_token"],
    }


@app.post("/device/heartbeat",
    tags=["Appareils Windows"],
)
def device_heartbeat(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(device_bearer),
    ],
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Device authentication required",
        )

    device = heartbeat_device(credentials.credentials)

    if device is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or revoked device credential",
        )

    return {
        "status": "ok",
        "device_id": device["id"],
        "hostname": device["hostname"],
        "last_seen_at": device["last_seen_at"],
    }


@app.delete(
    "/devices/{device_id}/credential",
    status_code=204,
    tags=["Appareils Windows"],
)
def devices_revoke_credential(
    device_id: UUID,
    user=Depends(require_admin),
):
    revoked = revoke_device_credential(
        user["organization_id"],
        device_id,
    )

    if not revoked:
        raise HTTPException(
            status_code=404,
            detail="Device credential not found",
        )

    return None


# ============================================================

# ============================================================
# DEVICE GROUP ROUTES
# ============================================================

from device_groups import (
    create_device_group,
    list_device_groups,
    get_device_group,
    list_group_devices,
    add_group_device,
    remove_group_device,
)


class CreateDeviceGroupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class DeviceGroupResponse(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    created_at: datetime


@app.post(
    "/device-groups",
    response_model=DeviceGroupResponse,
    status_code=201,
    tags=["Groupes d'appareils"],
)
def device_groups_create(
    payload: CreateDeviceGroupRequest,
    user=Depends(require_admin),
):
    try:
        return create_device_group(
            organization_id=user["organization_id"],
            name=payload.name,
        )
    except UniqueViolation as exc:
        raise HTTPException(
            status_code=409,
            detail="Device group already exists",
        ) from exc


@app.get(
    "/device-groups",
    response_model=list[DeviceGroupResponse],
    tags=["Groupes d'appareils"],
)
def device_groups_list(user=Depends(current_auth)):
    return list_device_groups(user["organization_id"])


@app.get(
    "/device-groups/{group_id}",
    response_model=DeviceGroupResponse,
    tags=["Groupes d'appareils"],
)
def device_groups_get(
    group_id: UUID,
    user=Depends(current_auth),
):
    group = get_device_group(
        user["organization_id"],
        group_id,
    )

    if group is None:
        raise HTTPException(
            status_code=404,
            detail="Device group not found",
        )

    return group



class AddGroupDeviceRequest(BaseModel):
    device_id: UUID


class GroupDeviceResponse(BaseModel):
    id: UUID
    organization_id: UUID
    hostname: str
    created_at: datetime
    last_seen_at: datetime | None


@app.get(
    "/device-groups/{group_id}/devices",
    response_model=list[GroupDeviceResponse],
    tags=["Groupes d'appareils"],
)
def group_devices_list(
    group_id: UUID,
    user=Depends(current_auth),
):
    group = get_device_group(user["organization_id"], group_id)

    if group is None:
        raise HTTPException(status_code=404, detail="Device group not found")

    return list_group_devices(user["organization_id"], group_id)


@app.post(
    "/device-groups/{group_id}/devices",
    status_code=201,
    tags=["Groupes d'appareils"],
)
def group_devices_add(
    group_id: UUID,
    payload: AddGroupDeviceRequest,
    user=Depends(require_admin),
):
    result = add_group_device(
        user["organization_id"],
        group_id,
        payload.device_id,
    )

    if result == "group_not_found":
        raise HTTPException(status_code=404, detail="Device group not found")

    if result == "device_not_found":
        raise HTTPException(status_code=404, detail="Device not found")

    if result == "already_member":
        raise HTTPException(status_code=409, detail="Device already in group")

    return {"status": "added"}


@app.delete(
    "/device-groups/{group_id}/devices/{device_id}",
    status_code=204,
    tags=["Groupes d'appareils"],
)
def group_devices_remove(
    group_id: UUID,
    device_id: UUID,
    user=Depends(require_admin),
):
    result = remove_group_device(
        user["organization_id"],
        group_id,
        device_id,
    )

    if result == "group_not_found":
        raise HTTPException(status_code=404, detail="Device group not found")

    if result == "not_member":
        raise HTTPException(status_code=404, detail="Device not in group")

    return None


# ============================================================
# MESSAGE ROUTES
# ============================================================

from message_targeting import configure_message_targets

from messages import (
    create_message,
    get_message,
    list_messages,
    update_message,
    publish_message,
)


class CreateMessageRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    priority: Literal["info", "important", "urgent"] = "info"


class UpdateMessageRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, min_length=1, max_length=10000)
    priority: Literal["info", "important", "urgent"] | None = None


class MessageResponse(BaseModel):
    id: UUID
    organization_id: UUID
    title: str
    body: str
    priority: Literal["info", "important", "urgent"]
    status: Literal["draft", "published"]
    created_at: datetime
    published_at: datetime | None
    created_by: UUID | None


@app.post("/messages", response_model=MessageResponse, status_code=201,
    tags=["Alertes"],
)
def messages_create(
    payload: CreateMessageRequest,
    user=Depends(require_admin),
):
    return create_message(
        organization_id=user["organization_id"],
        created_by=user["id"],
        title=payload.title,
        body=payload.body,
        priority=payload.priority,
    )


@app.get("/messages", response_model=list[MessageResponse],
    tags=["Alertes"],
)
def messages_list(user=Depends(current_auth)):
    return list_messages(user["organization_id"])


@app.get("/messages/{message_id}/receipts",
    tags=["Réception des alertes"],
)
def messages_receipts(
    message_id: UUID,
    user=Depends(require_admin),
):
    receipts = list_message_receipts(
        user["organization_id"],
        message_id,
    )

    if receipts is None:
        raise HTTPException(status_code=404, detail="Message not found")

    return receipts


@app.get("/messages/{message_id}", response_model=MessageResponse,
    tags=["Alertes"],
)
def messages_get(
    message_id: UUID,
    user=Depends(current_auth),
):
    message = get_message(user["organization_id"], message_id)

    if message is None:
        raise HTTPException(status_code=404, detail="Message not found")

    return message


@app.patch("/messages/{message_id}", response_model=MessageResponse,
    tags=["Alertes"],
)
def messages_update(
    message_id: UUID,
    payload: UpdateMessageRequest,
    user=Depends(require_admin),
):
    if not payload.model_fields_set:
        raise HTTPException(status_code=422, detail="No fields supplied")

    if any(
        getattr(payload, field) is None
        for field in payload.model_fields_set
    ):
        raise HTTPException(status_code=422, detail="Null values not allowed")

    result, message = update_message(
        organization_id=user["organization_id"],
        message_id=message_id,
        title=payload.title,
        body=payload.body,
        priority=payload.priority,
    )

    if result == "not_found":
        raise HTTPException(status_code=404, detail="Message not found")

    if result == "conflict":
        raise HTTPException(
            status_code=409,
            detail="Published messages cannot be modified",
        )

    return message



class ConfigureMessageTargetsRequest(BaseModel):
    target_type: Literal["all", "groups", "devices"]
    target_ids: list[UUID] = Field(default_factory=list)


@app.put("/messages/{message_id}/targets",
    tags=["Alertes"],
)
def messages_configure_targets(
    message_id: UUID,
    payload: ConfigureMessageTargetsRequest,
    user=Depends(require_admin),
):
    result = configure_message_targets(
        organization_id=user["organization_id"],
        message_id=message_id,
        target_type=payload.target_type,
        target_ids=payload.target_ids,
    )

    if result == "not_found":
        raise HTTPException(status_code=404, detail="Message not found")

    if result == "conflict":
        raise HTTPException(
            status_code=409,
            detail="Published messages cannot be modified",
        )

    if result in ("invalid_type", "invalid_targets", "duplicate_targets"):
        raise HTTPException(
            status_code=422,
            detail="Invalid message targets",
        )

    return {"status": "updated"}


@app.post(
    "/messages/{message_id}/publish",
    response_model=MessageResponse,
    tags=["Alertes"],
)
def messages_publish(
    message_id: UUID,
    user=Depends(require_admin),
):
    result, message = publish_message(
        user["organization_id"],
        message_id,
    )

    if result == "not_found":
        raise HTTPException(status_code=404, detail="Message not found")

    if result in ("invalid_targets", "invalid_target_type"):
        raise HTTPException(
            status_code=422,
            detail="Invalid message targets",
        )

    if result == "conflict":
        raise HTTPException(
            status_code=409,
            detail="Message already published",
        )

    return message


class DeviceMessageResponse(BaseModel):
    id: UUID
    title: str
    body: str
    priority: Literal["info", "important", "urgent"]
    published_at: datetime


@app.get("/device/messages", response_model=list[DeviceMessageResponse],
    tags=["Réception des alertes"],
)
def device_messages(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(device_bearer),
    ],
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Device authentication required",
        )

    messages = list_device_messages(credentials.credentials)

    if messages is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or revoked device credential",
        )

    return messages


class DeviceMessageAckResponse(BaseModel):
    status: Literal["received"]
    received_at: datetime


@app.post(
    "/device/messages/{message_id}/ack",
    response_model=DeviceMessageAckResponse,
    tags=["Réception des alertes"],
)
def device_message_ack(
    message_id: UUID,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(device_bearer),
    ],
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Device authentication required",
        )

    result, received_at = acknowledge_device_message(
        credentials.credentials,
        message_id,
    )

    if result == "unauthorized":
        raise HTTPException(
            status_code=401,
            detail="Invalid or revoked device credential",
        )

    if result == "not_found":
        raise HTTPException(
            status_code=404,
            detail="Message not found for this device",
        )

    return {
        "status": "received",
        "received_at": received_at,
    }



class DeviceMessageDisplayedResponse(BaseModel):
    status: Literal["displayed"]
    displayed_at: datetime


@app.post(
    "/device/messages/{message_id}/displayed",
    response_model=DeviceMessageDisplayedResponse,
    tags=["Réception des alertes"],
)
def device_message_displayed(
    message_id: UUID,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(device_bearer)],
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Device authentication required")

    result, displayed_at = acknowledge_device_message_displayed(
        credentials.credentials,
        message_id,
    )

    if result == "unauthorized":
        raise HTTPException(status_code=401, detail="Invalid or revoked device credential")

    if result == "not_found":
        raise HTTPException(status_code=404, detail="Message not found for this device")

    return {"status": "displayed", "displayed_at": displayed_at}
