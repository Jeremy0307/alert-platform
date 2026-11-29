<div align="center">

<img src="services/web/public/logo.svg" width="80" alt="AlertPlatform">

# AlertPlatform

**La communication interne, directement sur les postes de travail.**

Créez, ciblez et diffusez vos alertes sur les ordinateurs Windows de votre organisation depuis une interface centralisée.

![Status](https://img.shields.io/badge/Status-Functional_MVP-4F46E5)
![License](https://img.shields.io/badge/License-Proprietary-64748B)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4)
![React](https://img.shields.io/badge/React-19-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![.NET](https://img.shields.io/badge/.NET-8-512BD4)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1)

[Présentation](#présentation) · [Fonctionnalités](#fonctionnalités) · [Interface](#interface) · [Architecture](#architecture) · [Installation](#installation)

</div>

---

## Présentation

Comment informer rapidement les collaborateurs lorsque les canaux de communication habituels sont indisponibles ?

Une panne de messagerie, un incident informatique, une maintenance programmée ou une communication urgente nécessitent un canal de diffusion indépendant.

**AlertPlatform** répond à ce besoin en permettant aux organisations de diffuser des notifications directement sur les postes Windows de leurs collaborateurs, sans dépendre de leur messagerie électronique.

La plateforme centralise la création des alertes, la gestion des destinataires et le suivi de leur diffusion.

## Fonctionnalités

| Fonctionnalité | Description |
| :--- | :--- |
| Tableau de bord | Vue centralisée des ordinateurs, alertes et groupes. |
| Gestion des alertes | Création, modification des brouillons et publication. |
| Niveaux de priorité | Information, important et urgent. |
| Ciblage des destinataires | Diffusion globale, par groupe ou par ordinateur. |
| Gestion du parc | Enrôlement des ordinateurs et suivi de leur disponibilité. |
| Groupes | Organisation des ordinateurs par service ou département. |
| Collaborateurs | Gestion des comptes, rôles et droits d'accès. |
| Notifications Windows | Affichage natif directement sur le poste de travail. |
| Traçabilité | Suivi individuel de la réception et de l'affichage. |
| Multi-organisation | Cloisonnement des données par organisation. |

## Interface

### Tableau de bord

Une vision synthétique de l'activité de l'organisation, de la disponibilité du parc informatique et des dernières communications.

<img src="docs/screenshots/dashboard.png" width="100%" alt="Tableau de bord AlertPlatform">

### Gestion des alertes

Retrouvez les communications publiées et les brouillons, avec des filtres par statut et niveau de priorité.

<img src="docs/screenshots/alerts.png" width="100%" alt="Gestion des alertes">

### Création et ciblage

Rédigez une communication, définissez son niveau de priorité et sélectionnez précisément ses destinataires avant publication.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/create-alert.png" alt="Création d'une alerte"></td>
    <td width="50%"><img src="docs/screenshots/alert-targeting.png" alt="Ciblage des destinataires"></td>
  </tr>
  <tr>
    <td align="center">Création d'une alerte</td>
    <td align="center">Sélection des destinataires</td>
  </tr>
</table>

### Suivi de la diffusion

Chaque alerte dispose d'un suivi individuel permettant de connaître son état de diffusion sur les ordinateurs destinataires.

<img src="docs/screenshots/alert-tracking.png" width="100%" alt="Suivi des destinataires">

| Statut | Signification |
| :--- | :--- |
| En attente | Aucun accusé de réception enregistré. |
| Reçue | Le service Windows a confirmé la réception. |
| Affichée | Le notifier Windows a confirmé l'affichage. |

Une confirmation d'affichage ne constitue pas une confirmation de lecture.

### Gestion des ordinateurs

Identifiez les postes enregistrés et consultez leur disponibilité ainsi que leur dernière activité.

<img src="docs/screenshots/devices.png" width="100%" alt="Gestion des ordinateurs">

### Gestion des groupes

Structurez votre parc informatique par département, service ou équipe afin de cibler vos communications.

<img src="docs/screenshots/groups.png" width="100%" alt="Gestion des groupes">

### Gestion des collaborateurs

Administrez les accès à la plateforme grâce à trois niveaux de permissions.

<img src="docs/screenshots/collaborators.png" width="100%" alt="Gestion des collaborateurs">

| Rôle | Permissions |
| :--- | :--- |
| Owner | Administration de l'organisation et gestion des accès. |
| Admin | Gestion opérationnelle des alertes, ordinateurs et groupes. |
| Viewer | Consultation des informations en lecture seule. |

## Notifications Windows

Les notifications apparaissent directement dans la session Windows du collaborateur, au-dessus des applications ouvertes, sans leur retirer le focus.

<table>
  <tr>
    <td width="33%" valign="top"><img src="docs/screenshots/notification-info.png" alt="Notification information"></td>
    <td width="33%" valign="top"><img src="docs/screenshots/notification-important.png" alt="Notification importante"></td>
    <td width="33%" valign="top"><img src="docs/screenshots/notification-urgent.png" alt="Notification urgente"></td>
  </tr>
  <tr>
    <td align="center"><strong>Information</strong><br>Affichage pendant 10 secondes</td>
    <td align="center"><strong>Important</strong><br>Affichage pendant 30 secondes</td>
    <td align="center"><strong>Urgent</strong><br>Fermeture manuelle</td>
  </tr>
</table>

Le notifier dispose d'une interface native, d'une file de notifications, d'une gestion des doublons et d'un système de confirmation d'affichage.

## Architecture

AlertPlatform repose sur une architecture modulaire séparant le portail d'administration, les services backend et les composants Windows.

```mermaid
flowchart TD
    A[Administrateur] --> B[React / TypeScript]
    B --> C[Node.js / Express]
    C --> D[FastAPI]
    D <--> E[(PostgreSQL)]
    F[Windows Agent - .NET 8] <-->|API REST| D
    F <-->|Named Pipe| G[Windows Notifier - WinForms]
    G --> H[Collaborateur]
```

### Stack technique

| Composant | Technologies |
| :--- | :--- |
| Frontend | React 19, TypeScript, Vite |
| Interface | CSS, Lucide Icons |
| Passerelle web | Node.js, Express 5 |
| Backend | Python 3.13, FastAPI |
| Base de données | PostgreSQL 18, Alembic |
| Agent Windows | C#, .NET 8 Worker Service |
| Notifier Windows | C#, .NET 8, Windows Forms |
| Communication locale | Windows Named Pipes |
| Infrastructure | Docker, Docker Compose |
| Captures automatisées | Playwright, .NET |

### Cycle de vie d'une alerte

1. Création et ciblage depuis le portail web.
2. Publication via l'API REST.
3. Enregistrement des destinataires dans PostgreSQL.
4. Récupération de l'alerte par les agents Windows.
5. Confirmation de réception.
6. Transmission au notifier via un canal local.
7. Affichage dans la session utilisateur.
8. Remontée de la confirmation d'affichage.

## Structure du projet

```text
alert-platform/
├── docs/
│   ├── api/
│   └── screenshots/
├── infra/
├── scripts/
├── services/
│   ├── api/
│   ├── web/
│   ├── agent/
│   └── notifier/
├── tools/
│   └── screenshots/
└── README.md
```

## Installation

### Prérequis

- Docker et Docker Compose
- Node.js 24 et npm
- SDK .NET 8
- Windows pour les composants agent et notifier

### Cloner le dépôt

```bash
git clone https://github.com/Jeremy0307/alert-platform.git
cd alert-platform
```

### Backend

Copier `.env.example` vers `.env` :

```powershell
Copy-Item .env.example .env
```

Sous Linux :

```bash
cp .env.example .env
```

Remplacer `POSTGRES_PASSWORD` par un mot de passe fort, unique et compatible avec une URL de connexion.

Démarrer les services :

```bash
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
```

Appliquer les migrations :

```bash
docker compose --env-file .env -f infra/docker-compose.yml exec api alembic upgrade head
```

Créer le compte propriétaire :

```bash
docker compose --env-file .env -f infra/docker-compose.yml exec api python bootstrap_admin.py --organization "Mon organisation" --email "admin@example.com"
```

Le mot de passe est demandé de manière interactive (12 caractères minimum).

Vérifier les services :

```bash
docker compose --env-file .env -f infra/docker-compose.yml ps
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/health/db
```

Swagger UI : http://127.0.0.1:8000/docs

Par défaut, l'API est accessible uniquement en local.
Les variables `API_BIND_HOST` et `API_PORT` permettent d'adapter la configuration réseau.

HTTPS est nécessaire avant toute exposition en production.


### Portail web

Depuis la racine du projet, ouvrir un premier terminal PowerShell :

```powershell
cd services/web
npm ci

$env:NODE_ENV = "development"
$env:PORT = "3001"
$env:API_URL = "http://127.0.0.1:8000"
$env:PUBLIC_ORIGIN = "http://127.0.0.1:5173"

node server/index.mjs
```

Dans un second terminal, depuis la racine du projet :

```powershell
cd services/web
npm run dev
```

Ouvrir http://127.0.0.1:5173 dans le navigateur et utiliser le compte owner initialisé précédemment.

#### Variables de configuration

| Variable | Description |
| :--- | :--- |
| API_URL | Adresse du backend FastAPI |
| PORT | Port du serveur Express |
| PUBLIC_ORIGIN | Origine autorisée du portail |
| NODE_ENV | Environnement d'exécution |

#### Compilation et vérification

```bash
npm run lint
npm run build
```

Le mode production exige une origine publique HTTPS.


### Agent et notifier Windows

Depuis la racine du projet, publier les deux composants :

```powershell
dotnet publish services/agent/AlertPlatform.Agent.csproj -c Release -r win-x64 --self-contained true -o services/agent/publish

dotnet publish services/notifier/AlertPlatform.Notifier.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -o services/notifier/publish
```

#### Configuration et enrôlement

Configurer `Agent:ApiBaseUrl` dans `services/agent/publish/appsettings.json` avec l'adresse du backend.

Depuis le portail, générer un code temporaire d'enrôlement dans la gestion des ordinateurs.

Dans un terminal PowerShell administrateur :

```powershell
cd services/agent/publish
.\AlertPlatform.Agent.exe --enroll
```

Saisir le code temporaire lorsque celui-ci est demandé.

Le jeton appareil est chiffré avec DPAPI et conservé dans `%ProgramData%\AlertPlatform\device.dat`.

#### Installation du service Windows

Depuis le dossier de publication de l'agent, dans un terminal administrateur :

```powershell
$exe = (Resolve-Path ".\AlertPlatform.Agent.exe").Path

New-Service -Name "AlertPlatformAgent" `
    -BinaryPathName ('"' + $exe + '"') `
    -DisplayName "Alert Platform Agent" `
    -StartupType Automatic

Start-Service AlertPlatformAgent
Get-Service AlertPlatformAgent
```

Le dossier de publication doit rester accessible au service et ne doit pas être déplacé après installation.

#### Installation du notifier

Depuis la racine du projet, dans la session Windows du collaborateur :

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-notifier.ps1
```

Le notifier est installé dans le profil utilisateur et démarre automatiquement à l'ouverture de session.

L'agent fonctionne en arrière-plan comme service Windows. Le notifier assure l'affichage des communications dans la session utilisateur.

Cette procédure concerne une nouvelle installation. Ne pas réenrôler un ordinateur déjà configuré sans vérifier son installation existante.


## API REST

L'API FastAPI expose les opérations nécessaires à la gestion des organisations, utilisateurs, ordinateurs, groupes, alertes et confirmations de diffusion.

Les utilisateurs et les agents disposent de mécanismes d'authentification distincts.

- [Documentation API](docs/api/README.md)
- [Référence des endpoints](docs/api/ENDPOINTS.md)
- [Spécification OpenAPI](docs/api/openapi.json)

Documentation interactive disponible dans l'environnement de développement :

- Swagger UI : `/docs`
- ReDoc : `/redoc`
- OpenAPI : `/openapi.json`

## Sécurité

- Authentification des utilisateurs.
- Contrôle des accès selon les rôles.
- Isolation des données entre organisations.
- Authentification distincte des agents Windows.
- Enrôlement des ordinateurs par jeton.
- Protection locale des identifiants de l'agent.
- Secrets exclus du dépôt Git.

## Feuille de route

### Fonctionnalités disponibles

- [x] Infrastructure backend et base de données
- [x] Authentification et gestion des organisations
- [x] Enrôlement des ordinateurs Windows
- [x] Gestion des groupes
- [x] Création, ciblage et publication des alertes
- [x] Notifications Windows natives
- [x] Gestion des niveaux de priorité
- [x] Suivi de réception et d'affichage
- [x] Tableau de bord
- [x] Gestion des collaborateurs et permissions
- [x] Documentation API
- [x] Identité visuelle et interface d'administration

### Prochaines évolutions

- [ ] Installation et déploiement simplifiés des clients Windows
- [ ] Mise à jour automatique des agents
- [ ] Renforcement de la sécurité et configuration HTTPS
- [x] Tests automatisés du backend
- [ ] Intégration continue
- [ ] Supervision et observabilité
- [ ] Gestion des environnements de déploiement
- [ ] Préparation à une exploitation SaaS en production

## Licence

Copyright (c) 2026 Jeremy Derive. Tous droits réservés.

AlertPlatform est un logiciel propriétaire dont le code source est publiquement consultable.

Toute utilisation, modification, redistribution ou exploitation commerciale est soumise aux conditions du fichier [LICENSE](LICENSE).

Les composants tiers restent soumis à leurs licences respectives.


## Statut du projet

AlertPlatform est un **MVP fonctionnel en développement actif**.

La chaîne de diffusion, depuis le portail web jusqu'à l'affichage sur un poste Windows, est opérationnelle.

Des travaux de sécurisation, de déploiement et de fiabilisation restent nécessaires avant une mise en production.

---

<div align="center">

<img src="services/web/public/logo.svg" width="36" alt="AlertPlatform">

**AlertPlatform**

Internal communication. Directly to your people.

Développé par <a href="https://github.com/Jeremy0307">Jérémy Derive</a>

</div>
