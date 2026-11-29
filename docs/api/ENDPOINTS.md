# AlertPlatform - Endpoints API

Version : 0.1.0

Documentation generated from the FastAPI OpenAPI specification.

## GET `/health`

**Operation :** Health

**Authentification :** No Bearer authentication declared


**HTTP responses :** 200

## GET `/health/db`

**Operation :** Database Health

**Authentification :** No Bearer authentication declared


**HTTP responses :** 200

## POST `/auth/login`

**Operation :** Connexion utilisateur

**Authentification :** No Bearer authentication declared

Authentifie un utilisateur et retourne un jeton de session avec sa date d'expiration.

- JSON body : `#/components/schemas/LoginRequest`

**HTTP responses :** 200, 401, 422

## GET `/auth/me`

**Operation :** Utilisateur connecte

**Authentification :** UserBearerAuth

Retourne l'identifiant, l'organisation, l'adresse e-mail et le role de l'utilisateur authentifie.


**HTTP responses :** 200, 401

## POST `/auth/logout`

**Operation :** Deconnexion utilisateur

**Authentification :** UserBearerAuth

Revoque le jeton de session courant. Retourne une reponse vide en cas de succes.


**HTTP responses :** 204, 401

## GET `/organizations/me`

**Operation :** Organization Me

**Authentification :** UserBearerAuth


**HTTP responses :** 200

## GET `/users/me`

**Operation :** Users Me

**Authentification :** UserBearerAuth


**HTTP responses :** 200

## GET `/users`

**Operation :** Users List

**Authentification :** UserBearerAuth


**HTTP responses :** 200

## POST `/users`

**Operation :** Users Create

**Authentification :** UserBearerAuth

- JSON body : `#/components/schemas/CreateUserRequest`

**HTTP responses :** 201, 422

## PATCH `/users/{user_id}`

**Operation :** Users Update

**Authentification :** UserBearerAuth

- Parameter `user_id` (path)
- JSON body : `#/components/schemas/UpdateUserRequest`

**HTTP responses :** 200, 422

## GET `/devices`

**Operation :** Devices List

**Authentification :** UserBearerAuth


**HTTP responses :** 200

## POST `/devices/enrollment-tokens`

**Operation :** Devices Create Enrollment

**Authentification :** UserBearerAuth

- JSON body : `#/components/schemas/CreateEnrollmentRequest`

**HTTP responses :** 201, 422

## POST `/devices/enroll`

**Operation :** Devices Enroll

**Authentification :** No Bearer authentication declared

- JSON body : `#/components/schemas/EnrollDeviceRequest`

**HTTP responses :** 200, 422

## POST `/device/heartbeat`

**Operation :** Device Heartbeat

**Authentification :** DeviceBearerAuth


**HTTP responses :** 200

## DELETE `/devices/{device_id}/credential`

**Operation :** Devices Revoke Credential

**Authentification :** UserBearerAuth

- Parameter `device_id` (path)

**HTTP responses :** 204, 422

## GET `/device-groups`

**Operation :** Device Groups List

**Authentification :** UserBearerAuth


**HTTP responses :** 200

## POST `/device-groups`

**Operation :** Device Groups Create

**Authentification :** UserBearerAuth

- JSON body : `#/components/schemas/CreateDeviceGroupRequest`

**HTTP responses :** 201, 422

## GET `/device-groups/{group_id}`

**Operation :** Device Groups Get

**Authentification :** UserBearerAuth

- Parameter `group_id` (path)

**HTTP responses :** 200, 422

## GET `/device-groups/{group_id}/devices`

**Operation :** Group Devices List

**Authentification :** UserBearerAuth

- Parameter `group_id` (path)

**HTTP responses :** 200, 422

## POST `/device-groups/{group_id}/devices`

**Operation :** Group Devices Add

**Authentification :** UserBearerAuth

- Parameter `group_id` (path)
- JSON body : `#/components/schemas/AddGroupDeviceRequest`

**HTTP responses :** 201, 422

## DELETE `/device-groups/{group_id}/devices/{device_id}`

**Operation :** Group Devices Remove

**Authentification :** UserBearerAuth

- Parameter `group_id` (path)
- Parameter `device_id` (path)

**HTTP responses :** 204, 422

## GET `/messages`

**Operation :** Messages List

**Authentification :** UserBearerAuth


**HTTP responses :** 200

## POST `/messages`

**Operation :** Messages Create

**Authentification :** UserBearerAuth

- JSON body : `#/components/schemas/CreateMessageRequest`

**HTTP responses :** 201, 422

## GET `/messages/{message_id}/receipts`

**Operation :** Messages Receipts

**Authentification :** UserBearerAuth

- Parameter `message_id` (path)

**HTTP responses :** 200, 422

## GET `/messages/{message_id}`

**Operation :** Messages Get

**Authentification :** UserBearerAuth

- Parameter `message_id` (path)

**HTTP responses :** 200, 422

## PATCH `/messages/{message_id}`

**Operation :** Messages Update

**Authentification :** UserBearerAuth

- Parameter `message_id` (path)
- JSON body : `#/components/schemas/UpdateMessageRequest`

**HTTP responses :** 200, 422

## PUT `/messages/{message_id}/targets`

**Operation :** Messages Configure Targets

**Authentification :** UserBearerAuth

- Parameter `message_id` (path)
- JSON body : `#/components/schemas/ConfigureMessageTargetsRequest`

**HTTP responses :** 200, 422

## POST `/messages/{message_id}/publish`

**Operation :** Messages Publish

**Authentification :** UserBearerAuth

- Parameter `message_id` (path)

**HTTP responses :** 200, 422

## GET `/device/messages`

**Operation :** Device Messages

**Authentification :** DeviceBearerAuth


**HTTP responses :** 200

## POST `/device/messages/{message_id}/ack`

**Operation :** Device Message Ack

**Authentification :** DeviceBearerAuth

- Parameter `message_id` (path)

**HTTP responses :** 200, 422

## POST `/device/messages/{message_id}/displayed`

**Operation :** Device Message Displayed

**Authentification :** DeviceBearerAuth

- Parameter `message_id` (path)

**HTTP responses :** 200, 422

## Notes

Additional business errors may be returned even when not explicitly declared in OpenAPI.
