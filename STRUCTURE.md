# Structure du projet DevCloud Monitor

Liste de tous les fichiers et dossiers du projet, avec leur rôle.

## Racine du projet

| Élément | Description |
|---|---|
| `app/` | Code source de l'API (FastAPI) |
| `migrations/` | Migrations de la base de données (Alembic) |
| `pyproject.toml` | Configuration Poetry : nom du projet, version de Python, liste des dépendances |
| `poetry.lock` | Versions exactes de toutes les dépendances installées (généré par Poetry, ne pas modifier à la main) |
| `.env` | Secrets et réglages locaux : mot de passe de la base, clé JWT, clé AES, intervalle du collecteur (**jamais commité**) |
| `.env.example` | Modèle du `.env` sans les vraies valeurs, à copier et compléter |
| `.gitignore` | Fichiers ignorés par Git (`.env`, `.venv`, caches Python) |
| `alembic.ini` | Configuration d'Alembic (emplacement des migrations, journalisation) |
| `Dockerfile` | Recette de construction de l'image de l'API : Python 3.13, dépendances Poetry, code, utilisateur non-root, migrations puis démarrage d'uvicorn |
| `.dockerignore` | Fichiers exclus de l'image Docker (notamment `.env`) |
| `docker-compose.yml` | Lance les deux conteneurs (`db` : PostgreSQL, `api` : l'API), gère l'ordre de démarrage, le réseau, les healthchecks et le volume de données |

## `app/` : code de l'API

| Élément | Description |
|---|---|
| `__init__.py` | Fichier vide qui fait de `app` un package Python importable |
| `main.py` | Point d'entrée : crée l'application FastAPI, branche les routers, démarre le collecteur périodique au lancement (`lifespan`), routes `/health` et `/health/db` |
| `config.py` | Lit le fichier `.env` et expose tous les réglages dans l'objet `settings` (pydantic-settings) |
| `database.py` | Connexion à PostgreSQL (`engine`) et session SQLModel ouverte pour chaque requête (`get_session`) |
| `reset_password.py` | Script de secours pour réinitialiser un mot de passe directement en base (`python -m app.reset_password <utilisateur>`) |

### `app/core/` : sécurité et briques transverses

| Fichier | Description |
|---|---|
| `__init__.py` | Marqueur de package |
| `security.py` | Hachage des mots de passe (Argon2), création et vérification des tokens JWT |
| `crypto.py` | Chiffrement et déchiffrement AES-256-GCM des identifiants SSH stockés en base |
| `deps.py` | Dépendances FastAPI réutilisables : session (`SessionDep`), utilisateur connecté (`CurrentUser`), administrateur (`AdminUser`) |

### `app/models/` : tables de la base (SQLModel)

| Fichier | Description |
|---|---|
| `__init__.py` | Importe tous les modèles pour qu'Alembic détecte toutes les tables |
| `base.py` | Fonction commune `utcnow()` (date et heure actuelles en UTC) |
| `user.py` | Table `user` : identifiant, mot de passe haché, rôle (admin / viewer), date de création |
| `host.py` | Table `host` : nom, IP, port et utilisateur SSH, mot de passe chiffré, état (`is_up`, `last_seen`, `os_info`) |
| `metric.py` | Table `metric` : historique des mesures (CPU, RAM, disque, charge), supprimé avec la machine (cascade) |
| `job.py` | Table `job` : commandes exécutées à distance, sert aussi de journal d'audit (qui, quoi, où, quand, résultat) |

### `app/schemas/` : formats d'entrée et de sortie (Pydantic)

| Fichier | Description |
|---|---|
| `__init__.py` | Marqueur de package |
| `user.py` | `UserCreate`, `UserRead`, `Token`, `PasswordChange`, `PasswordReset` |
| `host.py` | `HostCreate` (validation de l'IP et du port), `HostUpdate`, `HostRead` (sans aucun secret) |
| `metrics.py` | `HostMetrics`, `PingResult`, `MetricRead`, `HostStatus`, `DashboardResponse` |
| `job.py` | `CommandInfo`, `JobCreate`, `BroadcastCreate`, `JobRead` |

### `app/routers/` : routes de l'API (une section de `/docs` par fichier)

| Fichier | Routes |
|---|---|
| `__init__.py` | Marqueur de package |
| `auth.py` | `/auth/register`, `/auth/login`, `/auth/me`, `/auth/users`, `/auth/me/password`, `/auth/users/{id}/password` |
| `hosts.py` | CRUD des machines : `GET/POST /hosts`, `GET/PATCH/DELETE /hosts/{id}` |
| `monitoring.py` | `/hosts/{id}/ping`, `/hosts/{id}/metrics/live`, `/hosts/{id}/metrics`, `/dashboard` |
| `jobs.py` | `/commands`, `/hosts/{id}/jobs`, `/jobs/broadcast`, `/jobs`, `/jobs/{id}` |

### `app/services/` : logique métier

| Fichier | Description |
|---|---|
| `__init__.py` | Marqueur de package |
| `ssh_service.py` | Connexion SSH avec Paramiko : déchiffrement du mot de passe, exécution de commandes, gestion des erreurs (identifiants refusés, machine injoignable) |
| `metrics.py` | Commandes Linux de collecte (`/proc/stat`, `/proc/meminfo`, `df`, `/etc/os-release`…) et analyse de leurs résultats |
| `collector.py` | Collecteur asyncio : interroge toutes les machines en parallèle (`asyncio.to_thread` + `asyncio.gather`), enregistre les mesures, tourne en boucle toutes les 30 s |
| `jobs.py` | Liste blanche des commandes autorisées (`AllowedCommand`) et leur exécution |

## `migrations/` : historique de la base (Alembic)

| Élément | Description |
|---|---|
| `env.py` | Script exécuté par Alembic : lit l'URL de la base dans `.env` et compare les modèles à la base réelle |
| `script.py.mako` | Modèle utilisé pour générer chaque nouveau fichier de migration |
| `versions/` | Les migrations, appliquées dans l'ordre |
| `versions/.gitkeep` | Fichier vide qui permet à Git de conserver le dossier |
| `versions/bb7ac1cbc972_creation_des_tables_user_et_host.py` | Migration 1 : création des tables `user` et `host` |
| `versions/24d44b50cb60_ajout_de_la_table_metric.py` | Migration 2 : ajout de la table `metric` |
| `versions/814d6599783d_ajout_de_la_table_job.py` | Migration 3 : ajout de la table `job` |

## Éléments générés automatiquement (à ignorer)

| Élément | Description |
|---|---|
| `.git/` | Base interne de Git (historique des commits) |
| `__pycache__/` | Cache Python généré automatiquement, ignoré par Git, supprimable sans risque |
| `.venv/` | Environnement virtuel Poetry, s'il est créé dans le projet (ignoré par Git) |
