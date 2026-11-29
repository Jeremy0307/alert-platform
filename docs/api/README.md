# Alert Platform — Documentation API

## Architecture

- FastAPI : API métier et authentification
- Express : passerelle web authentifiée
- PostgreSQL : stockage des données
- Agent Windows : récupération des alertes et accusés

## Authentification

Les utilisateurs s'authentifient avec leur adresse e-mail et leur mot de passe.
Les mots de passe sont protégés par Argon2.

Les sessions API durent 12 heures. Les tokens de session sont stockés
sous forme de hash SHA-256.

Le portail utilise un cookie HttpOnly pour sa session Express.

Les agents Windows utilisent des credentials individuels, distincts
des sessions utilisateurs.

## Rôles

- owner : administration et gestion des droits utilisateurs
- admin : administration opérationnelle
- viewer : accès aux opérations de lecture autorisées

Les autorisations exactes sont définies par chaque endpoint.

## Organisation

Les opérations métier sont limitées à l'organisation associée
à l'identité authentifiée.

## Alertes

Priorités : info, important, urgent.

Statuts : draft, published.

Ciblage : all, groups, devices.

Une alerte publiée ne peut plus être modifiée.

## Accusés

- received_at : première réception enregistrée par le serveur
- displayed_at : premier affichage confirmé par le notifier Windows

Un affichage confirmé ne constitue pas une preuve de lecture humaine.

## Documentation interactive

- /docs : Swagger UI
- /redoc : ReDoc
- /openapi.json : contrat OpenAPI

Ces interfaces ne doivent pas être exposées publiquement sans
protection appropriée.

## Regeneration

With the API running, execute the following command from the repository root:

```powershell
python scripts/generate-api-docs.py --url http://127.0.0.1:8000
```

The script updates `openapi.json` and `ENDPOINTS.md` from the live OpenAPI specification.
