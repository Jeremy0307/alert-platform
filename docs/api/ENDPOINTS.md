# Alert Platform — Endpoints API

Version : 0.1.0

Documentation générée depuis le contrat OpenAPI de FastAPI.

## GET `/health`

**Opération :** Health

**Authentification :** aucune déclaration Bearer dans OpenAPI


**Réponses documentées :** 200

## GET `/health/db`

**Opération :** Database Health

**Authentification :** aucune déclaration Bearer dans OpenAPI


**Réponses documentées :** 200

## POST `/auth/login`

**Opération :** Login

**Authentification :** aucune déclaration Bearer dans OpenAPI

- Corps JSON : `#/components/schemas/LoginRequest`

**Réponses documentées :** 200, 422

## GET `/auth/me`

**Opération :** Me

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## POST `/auth/logout`

**Opération :** Logout

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 204

## GET `/organizations/me`

**Opération :** Organization Me

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## GET `/users/me`

**Opération :** Users Me

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## GET `/users`

**Opération :** Users List

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## POST `/users`

**Opération :** Users Create

**Authentification :** Bearer déclaré dans OpenAPI

- Corps JSON : `#/components/schemas/CreateUserRequest`

**Réponses documentées :** 201, 422

## PATCH `/users/{user_id}`

**Opération :** Users Update

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `user_id` (path)
- Corps JSON : `#/components/schemas/UpdateUserRequest`

**Réponses documentées :** 200, 422

## GET `/devices`

**Opération :** Devices List

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## POST `/devices/enrollment-tokens`

**Opération :** Devices Create Enrollment

**Authentification :** Bearer déclaré dans OpenAPI

- Corps JSON : `#/components/schemas/CreateEnrollmentRequest`

**Réponses documentées :** 201, 422

## POST `/devices/enroll`

**Opération :** Devices Enroll

**Authentification :** aucune déclaration Bearer dans OpenAPI

- Corps JSON : `#/components/schemas/EnrollDeviceRequest`

**Réponses documentées :** 200, 422

## POST `/device/heartbeat`

**Opération :** Device Heartbeat

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## DELETE `/devices/{device_id}/credential`

**Opération :** Devices Revoke Credential

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `device_id` (path)

**Réponses documentées :** 204, 422

## GET `/device-groups`

**Opération :** Device Groups List

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## POST `/device-groups`

**Opération :** Device Groups Create

**Authentification :** Bearer déclaré dans OpenAPI

- Corps JSON : `#/components/schemas/CreateDeviceGroupRequest`

**Réponses documentées :** 201, 422

## GET `/device-groups/{group_id}`

**Opération :** Device Groups Get

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `group_id` (path)

**Réponses documentées :** 200, 422

## GET `/device-groups/{group_id}/devices`

**Opération :** Group Devices List

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `group_id` (path)

**Réponses documentées :** 200, 422

## POST `/device-groups/{group_id}/devices`

**Opération :** Group Devices Add

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `group_id` (path)
- Corps JSON : `#/components/schemas/AddGroupDeviceRequest`

**Réponses documentées :** 201, 422

## DELETE `/device-groups/{group_id}/devices/{device_id}`

**Opération :** Group Devices Remove

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `group_id` (path)
- Paramètre `device_id` (path)

**Réponses documentées :** 204, 422

## GET `/messages`

**Opération :** Messages List

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## POST `/messages`

**Opération :** Messages Create

**Authentification :** Bearer déclaré dans OpenAPI

- Corps JSON : `#/components/schemas/CreateMessageRequest`

**Réponses documentées :** 201, 422

## GET `/messages/{message_id}/receipts`

**Opération :** Messages Receipts

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)

**Réponses documentées :** 200, 422

## GET `/messages/{message_id}`

**Opération :** Messages Get

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)

**Réponses documentées :** 200, 422

## PATCH `/messages/{message_id}`

**Opération :** Messages Update

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)
- Corps JSON : `#/components/schemas/UpdateMessageRequest`

**Réponses documentées :** 200, 422

## PUT `/messages/{message_id}/targets`

**Opération :** Messages Configure Targets

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)
- Corps JSON : `#/components/schemas/ConfigureMessageTargetsRequest`

**Réponses documentées :** 200, 422

## POST `/messages/{message_id}/publish`

**Opération :** Messages Publish

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)

**Réponses documentées :** 200, 422

## GET `/device/messages`

**Opération :** Device Messages

**Authentification :** Bearer déclaré dans OpenAPI


**Réponses documentées :** 200

## POST `/device/messages/{message_id}/ack`

**Opération :** Device Message Ack

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)

**Réponses documentées :** 200, 422

## POST `/device/messages/{message_id}/displayed`

**Opération :** Device Message Displayed

**Authentification :** Bearer déclaré dans OpenAPI

- Paramètre `message_id` (path)

**Réponses documentées :** 200, 422

## Remarques

Les codes de réponse ci-dessus proviennent du contrat OpenAPI.
Les erreurs métier supplémentaires (401, 403, 404, 409, etc.)
peuvent être retournées par les handlers sans être toutes
déclarées explicitement dans le contrat.
