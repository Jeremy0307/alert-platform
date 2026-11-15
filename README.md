# Alert Platform

Plateforme de diffusion d'alertes internes sur les ordinateurs Windows d'une organisation.

Les administrateurs peuvent créer, cibler et publier des alertes depuis un portail web, puis suivre leur réception et leur affichage sur chaque ordinateur destinataire.

> **Statut :** prototype fonctionnel en développement actif. Non prêt pour une exposition publique en production.

## Fonctionnalités

- Authentification et gestion des utilisateurs par organisation.
- Enregistrement et gestion des ordinateurs Windows.
- Création de groupes d'ordinateurs.
- Création d'alertes avec trois priorités : information, importante et urgente.
- Ciblage de tous les ordinateurs, de groupes ou de postes spécifiques.
- Publication des alertes depuis le portail.
- Réception par un service Windows .NET 8.
- Affichage par une application Windows Forms.
- Suivi des accusés de réception et d'affichage.

## Suivi des alertes

| Statut | Signification |
| --- | --- |
| En attente | Aucun accusé de réception enregistré. |
| Reçue | Le service Windows a confirmé la réception. |
| Affichée | Le notifier Windows a confirmé l'affichage. |

**Attention :** une alerte affichée n'est pas nécessairement lue par l'utilisateur.

## Architecture

- **Frontend :** React 19, TypeScript et Vite.
- **Passerelle web :** Node.js et Express 5.
- **API :** Python 3.13 et FastAPI.
- **Base de données :** PostgreSQL 18 et Alembic.
- **Agent Windows :** C# et .NET 8 Worker Service.
- **Notifier Windows :** C#, .NET 8 et Windows Forms.
- **Infrastructure :** Docker et Docker Compose.

### Flux de communication

1. L'administrateur publie une alerte depuis React.
2. Express transmet la requête authentifiée à FastAPI.
3. FastAPI enregistre les destinataires dans PostgreSQL.
4. Le service Windows récupère les alertes qui lui sont destinées.
5. Le service confirme leur réception.
6. Le notifier affiche les alertes dans la session Windows.
7. Le notifier confirme leur affichage.
8. Le portail permet de consulter les accusés enregistrés.

## Structure du projet

- `infra/` : infrastructure Docker Compose.
- `services/api/` : API FastAPI et migrations Alembic.
- `services/web/` : portail React et serveur Express.
- `services/agent/` : service Windows .NET 8.
- `services/notifier/` : notifications Windows Forms.

## Installation

Prérequis : Docker, Docker Compose, Node.js, npm et SDK .NET 8 pour le développement Windows.

Créer un fichier `.env` à la racine avec les variables `POSTGRES_DB`, `POSTGRES_USER` et `POSTGRES_PASSWORD`.

Ne jamais versionner les secrets.

Démarrer PostgreSQL et FastAPI :

`docker compose --env-file .env -f infra/docker-compose.yml up -d --build`

Vérifier les conteneurs :

`docker compose --env-file .env -f infra/docker-compose.yml ps`

**Attention :** la configuration actuelle expose l’API sur `192.168.1.58:8000`, une adresse propre à l’environnement de développement.

## Développement web

Le portail utilise React 19, TypeScript et Vite.
Express 5 assure la communication avec FastAPI.

Depuis `services/web/` :

- `npm ci` : installer les dépendances.
- `npm run dev` : démarrer Vite.
- `npm run build` : compiler le frontend.
- `npm run lint` : vérifier le code.

Le serveur Express se trouve dans `services/web/server/index.mjs`.
Il utilise les variables `API_URL`, `PORT`, `PUBLIC_ORIGIN` et `NODE_ENV`.
Attention : `npm run dev` démarre Vite, pas Express.

## Développement Windows

Deux applications .NET 8 composent le client Windows :

- **AlertPlatform.Agent** : service Windows qui communique avec FastAPI.
- **AlertPlatform.Notifier** : application WinForms qui affiche les alertes.

Compilation de l’agent :
`dotnet build services/agent/AlertPlatform.Agent.csproj`

Compilation du notifier sous Windows :
`dotnet build services/notifier/AlertPlatform.Notifier.csproj`

L’adresse de l’API est définie par `Agent:ApiBaseUrl` dans `services/agent/appsettings.json`.

## API REST

L’API est développée avec FastAPI.

Elle permet de gérer :
- L’authentification des utilisateurs.
- Les utilisateurs et les organisations.
- Les ordinateurs et leur enrôlement.
- Les groupes d’ordinateurs.
- La création, le ciblage et la publication des alertes.
- La récupération des alertes par les agents Windows.
- Les accusés de réception et d’affichage.

Les endpoints administrateurs et agents utilisent des mécanismes d’authentification distincts.

Une documentation OpenAPI interactive sera disponible via Swagger UI, avec un accès protégé.

## Sécurité

- Authentification obligatoire pour les opérations protégées.
- Contrôle des autorisations selon les rôles.
- Isolation des données entre organisations.
- Vérification des droits des agents Windows.
- Secrets exclus du dépôt Git.

Avant toute mise en production : prévoir HTTPS, sauvegardes, supervision et audit de sécurité.

## Contribution

1. Créer une branche Git dédiée.
2. Effectuer des modifications ciblées.
3. Compiler et tester les composants concernés.
4. Ne jamais committer de secrets ou de fichiers générés.
5. Documenter les nouveaux endpoints et changements fonctionnels.

## Feuille de route

- Documentation API interactive.
- Amélioration du suivi des alertes.
- Automatisation du déploiement des agents Windows.
- Tests automatisés et supervision.
- Configuration adaptée à plusieurs environnements.
