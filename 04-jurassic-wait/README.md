# Jurassic Wait — Predictive Analytics & Fullstack Deployment

Application web qui estime les temps d'attente des trois attractions du parc fictif **Jurassic Wait** — T-Rex Escape, Raptor River et Jurassic Safari — à partir de deux années d'historique.

Les données sont nettoyées et consolidées dans MongoDB, un modèle de régression est entraîné avec scikit-learn, puis servi par une API FastAPI et une interface React. L'ensemble se lance avec Docker Compose.

> ⚠️ Le parc, les relevés et les vacances scolaires sont **entièrement fictifs**. Les estimations sont des ordres de grandeur issus de l'historique : elles ne garantissent pas les temps d'attente réels.

## Sommaire

- [Architecture](#architecture)
- [Structure du dépôt](#structure-du-dépôt)
- [Prérequis](#prérequis)
- [Démarrage rapide avec Docker Compose](#démarrage-rapide-avec-docker-compose)
- [Développement local sans Docker](#développement-local-sans-docker)
- [Pipeline de données et modèle](#pipeline-de-données-et-modèle)
- [API de prédiction](#api-de-prédiction)
- [Journalisation des prédictions](#journalisation-des-prédictions)
- [Frontend](#frontend)
- [Docker Compose](#docker-compose)
- [Tests et intégration continue](#tests-et-intégration-continue)
- [Recette technique](#recette-technique)
- [Workflow Git](#workflow-git)
- [Limites](#limites)

---

## Architecture

```
            ┌──────────────── Préparation (une fois) ────────────────┐
3 CSV bruts ──► Notebook : ETL ──► MongoDB historical_waits ──► Notebook : ML
                                                                    │
                                                    backend/assets/jurassic_model.joblib
                                                                    │ chargé au démarrage
            ┌──────────────── Docker Compose ─────────────────────────▼──────┐
Navigateur ─┼─► localhost:8080 ─► Nginx (frontend)                           │
            │                      ├── /        → application React          │
            │                      └── /api/... → FastAPI (backend:8000) ────┼─► MongoDB (mongo:27017)
            └────────────────────────────────────────────────────────────────┘     prediction_logs
```

| Composant | Technologies | Dossier |
|---|---|---|
| Pipeline data / ML | pandas, PyMongo, scikit-learn, Joblib, Jupyter | `model_pipeline/` |
| API | FastAPI, Pydantic, PyMongo | `backend/` |
| Interface | React, Vite, Tailwind CSS, Nginx | `frontend/` |
| Base de données | MongoDB 7.0 | service `mongo` |
| Intégration continue | GitHub Actions | `.github/workflows/` (racine du dépôt) |

## Structure du dépôt

```
holbertonschool-data-prediction-bootcamp/
├── .github/workflows/jurassic-wait-ci.yml
└── 04-jurassic-wait/
    ├── README.md
    ├── .env.example
    ├── .gitignore
    ├── docker-compose.yml
    ├── scripts/recette.sh
    ├── model_pipeline/
    │   ├── data/
    │   │   ├── raw/                     # t_rex_escape.csv, raptor_river.csv, jurassic_safari.csv (non modifiés)
    │   │   └── dictionnaire_donnees.md
    │   ├── notebook_pipeline.ipynb
    │   └── requirements.txt
    ├── backend/
    │   ├── main.py
    │   ├── requirements.txt
    │   ├── pytest.ini
    │   ├── Dockerfile
    │   ├── .dockerignore
    │   ├── tests/test_api.py
    │   └── assets/jurassic_model.joblib
    └── frontend/
        ├── Dockerfile
        ├── .dockerignore
        ├── nginx.conf
        ├── package.json
        ├── package-lock.json
        ├── vite.config.js
        ├── index.html
        └── src/
```

## Prérequis

| Outil | Version | Usage |
|---|---|---|
| Docker + Docker Compose v2 | récent | lancer la plateforme complète |
| Python | 3.11 ou 3.12 | préparation des données, développement de l'API |
| Node.js + npm | 20.19+ ou 22.12+ | développement du frontend (inutile avec Docker) |
| Git | — | workflow du projet |
| VS Code + extensions Python et Jupyter | recommandé | notebook |

---

## Démarrage rapide avec Docker Compose

Toutes les commandes partent de `04-jurassic-wait/`.

```bash
# 1. Variables d'environnement
cp .env.example .env

# 2. Démarrer MongoDB seul
docker compose up -d --wait mongo

# 3. Première installation uniquement : charger les historiques dans MongoDB
cd model_pipeline
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
#    → ouvrir notebook_pipeline.ipynb, sélectionner le noyau .venv, exécuter les sections 0 à 2
deactivate && cd ..

# 4. Construire et lancer toute la stack
docker compose up --build -d --wait
docker compose ps        # mongo, backend, frontend : healthy
```

Application : **http://localhost:8080**

- L'étape 3 n'est nécessaire qu'une fois : les données restent dans le volume Docker `mongo_data`.
- L'artefact `backend/assets/jurassic_model.joblib` est versionné : **aucun réentraînement** n'est nécessaire. La section 3 du notebook le régénère à l'identique si besoin (`random_state=42`).
- Le démarrage de la stack ne relance ni l'ETL ni l'entraînement.

---

## Développement local sans Docker

### Variables d'environnement

```bash
cp .env.example .env
```

| Variable | Rôle | Valeur locale |
|---|---|---|
| `MONGO_URI` | Connexion MongoDB depuis le poste (notebook, API avec uvicorn) | `mongodb://localhost:27017` |
| `MONGO_DB` | Nom de la base | `jurassic_park` |
| `CORS_ORIGINS` | Origines autorisées à appeler l'API lancée sur le poste | `http://localhost:5173,http://127.0.0.1:5173` |

Le fichier `.env` n'est jamais versionné. Dans Docker Compose, l'API utilise `mongodb://mongo:27017`, défini dans `docker-compose.yml`.

### MongoDB

```bash
docker compose up -d --wait mongo
```

Le port 27017 n'est publié que sur `127.0.0.1` : la base est inaccessible depuis le réseau.

### Notebook

```bash
cd model_pipeline
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m ipykernel install --user --name jurassic-wait --display-name "Python (jurassic-wait)"
```

Ouvrir `model_pipeline/notebook_pipeline.ipynb`, sélectionner le noyau `model_pipeline/.venv` (ou « Python (jurassic-wait) »), puis **Redémarrer → Exécuter tout**.

### API

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload        # http://127.0.0.1:8000/docs
```

### Frontend

```bash
cd frontend
npm ci
npm run dev                      # http://localhost:5173
npm run build                    # build de production dans frontend/dist
```

---

## Pipeline de données et modèle

Le notebook `model_pipeline/notebook_pipeline.ipynb` est organisé en sections exécutables dans l'ordre, depuis un noyau neuf.

### 1. ETL et ingestion MongoDB

Les trois exports (8 796 lignes chacun, du 01/01/2023 au 30/12/2024) présentaient les mêmes défauts :

| Anomalie | Traitement |
|---|---|
| Deux formats de date (`AAAA-MM-JJ`, `JJ/MM/AAAA`) | conversion explicite des deux formats |
| Dates inexistantes (ex. 30 février) | ligne écartée |
| Météo saisie en minuscules avec espaces (`' sunny '`) | normalisation vers `Sunny`, `Cloudy`, `Rainy`, `Storm` |
| `day_of_week` vide | reconstitué depuis la date si celle-ci est valide |
| Doublons exacts | supprimés après harmonisation |
| Heure hors 9–20 (`25`) | ligne écartée |
| Attente négative (`-5`) | ligne écartée — la cible n'est **jamais imputée** |

| Attraction | Lues | Écartées | Conservées |
|---|---|---|---|
| T-Rex Escape | 8 796 | 36 | 8 760 |
| Raptor River | 8 796 | 36 | 8 760 |
| Jurassic Safari | 8 796 | 36 | 8 760 |
| **Total** | **26 388** | **108** | **26 280** |

8 760 = 730 jours × 12 créneaux : chaque créneau de la période possède exactement un relevé valide.

Chargement dans `jurassic_park.historical_waits` par **upsert** sur la clé `(attraction_id, date, hour)`, protégée par un **index unique** : l'import peut être relancé sans créer de doublons, et aucune autre collection n'est modifiée.

### 2. Variables et séparation chronologique

- **Variables `X`** : `attraction_id`, `day_of_week`, `hour`, `weather`, `is_school_holiday` — les informations connues au moment d'une demande.
- **Cible `y`** : `wait_time_minutes`, connue seulement après le passage des visiteurs.
- `date` sert à découper l'historique ; elle n'est pas une entrée du modèle.

Découpage **par journées entières**, du passé vers le futur, identique pour les trois attractions :

| Ensemble | Période | Jours | Observations |
|---|---|---|---|
| Entraînement | 01/01/2023 → 24/05/2024 | 510 | 18 360 |
| Validation | 25/05/2024 → 11/09/2024 | 110 | 3 960 |
| Test | 12/09/2024 → 30/12/2024 | 110 | 3 960 |

### 3. Modèles, sélection et export

- **Baseline** : `DummyRegressor(strategy="median")`, qui prédit toujours 38 minutes.
- **Random Forest** : `RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)` dans un pipeline avec `OneHotEncoder(handle_unknown="ignore")` sur les catégories.

MAE en minutes :

| Attraction | Baseline (validation) | Random Forest (validation) | Random Forest (test) |
|---|---|---|---|
| Jurassic Safari | 14,20 | 7,02 | 6,58 |
| Raptor River | 19,59 | 7,64 | 7,11 |
| T-Rex Escape | 25,16 | 10,30 | 9,51 |
| **Global** | **19,65** | **8,32** | **7,73** |

**Modèle retenu : Random Forest**, choisi sur la validation (−58 % d'erreur), puis évalué une seule fois sur le test.

L'artefact `backend/assets/jurassic_model.joblib` contient le pipeline entraîné (prétraitement + modèle), `feature_columns`, `model_name`, `model_version` (`1.0.0`) et des métadonnées (version de scikit-learn, période d'entraînement, MAE). `scikit-learn==1.7.2` est figé dans le notebook et l'API pour garantir le rechargement.

---

## API de prédiction

L'API charge l'artefact **une seule fois au démarrage** et ne lance aucun entraînement.

| Méthode | Route | Réponse |
|---|---|---|
| GET | `/health` | `200 {"status": "ok", "model_version": "1.0.0"}` si le modèle est chargé, sinon `503` |
| POST | `/predict` | estimations des trois attractions |

### Contrat de `POST /predict`

| Champ | Valeurs acceptées |
|---|---|
| `day_of_week` | `Monday` … `Sunday` |
| `hour` | entier de 9 à 20 |
| `weather` | `Sunny`, `Cloudy`, `Rainy`, `Storm` |
| `is_school_holiday` | entier `0` ou `1` |

Validation Pydantic **stricte** : champ supplémentaire, valeur hors contrat ou mauvais type (`"14"`, `14.5`, `true`) → **422**, sans appel au modèle.

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1}'
```

```json
{
  "predictions": [
    {"attraction_id": "t_rex_escape", "predicted_wait_time": 115.92},
    {"attraction_id": "raptor_river", "predicted_wait_time": 86.25},
    {"attraction_id": "jurassic_safari", "predicted_wait_time": 77.87}
  ],
  "model_name": "Random Forest",
  "model_version": "1.0.0"
}
```

| Code | Situation |
|---|---|
| 200 | prédiction calculée et journalisée |
| 422 | requête hors contrat |
| 503 | modèle ou journal des prédictions indisponible |
| 500 | erreur interne de calcul (détail uniquement dans les logs serveur) |

| Variable | Rôle | Défaut |
|---|---|---|
| `MODEL_PATH` | chemin de l'artefact | `backend/assets/jurassic_model.joblib` |
| `MONGO_URI` | connexion MongoDB | aucun (obligatoire pour journaliser) |
| `MONGO_DB` | base | `jurassic_park` |
| `CORS_ORIGINS` | origines autorisées | `http://localhost:5173,http://127.0.0.1:5173` |

---

## Journalisation des prédictions

Chaque réponse **200** de `/predict` crée **un document** dans `jurassic_park.prediction_logs`, collection distincte de `historical_waits` :

```json
{
  "input": {"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1},
  "predictions": [
    {"attraction_id": "t_rex_escape", "predicted_wait_time": 115.92},
    {"attraction_id": "raptor_river", "predicted_wait_time": 86.25},
    {"attraction_id": "jurassic_safari", "predicted_wait_time": 77.87}
  ],
  "model_name": "Random Forest",
  "model_version": "1.0.0",
  "timestamp_utc": ISODate("…")
}
```

- **Aucune donnée personnelle** : ni adresse IP, ni en-têtes, ni identité.
- **Requête invalide (422)** : jamais journalisée.
- **Panne de MongoDB** : l'API répond **503** (« Journal des prédictions indisponible : la prédiction n'a pas été enregistrée ») sans renvoyer de prédiction. Le détail technique reste dans les logs du serveur, sans la chaîne de connexion. Dès que la base revient, la journalisation reprend sans redémarrer l'API.
- `timestamp_utc` est une vraie **Date BSON** en UTC, indexée.

**Ce que les logs permettent** : retrouver chaque prévision consultée (conditions, estimations, moment, version du modèle), mesurer l'usage du service et comparer les prédictions avant et après un changement de version.

**Ce qu'ils ne permettent pas** : mesurer la précision réelle du modèle. Ils contiennent des **estimations**, pas les temps d'attente **observés** ensuite ; sans cette vérité terrain, on ne peut pas calculer de MAE de production ni détecter une dégradation du modèle.

---

## Frontend

Interface responsive (ordinateur et mobile) : présentation du parc, formulaire des conditions de visite, estimations des trois attractions.

- Libellés en français, valeurs envoyées conformes au contrat (`Samedi` → `Saturday`, nombres pour `hour` et `is_school_holiday`).
- Résultats associés par `attraction_id`, indépendamment de l'ordre de la réponse ; l'attente la plus courte est mise en avant.
- États distincts : initial, chargement, succès, erreur. Un seul envoi par soumission, délai maximal de 10 s, bouton **Réessayer**, anciennes estimations masquées pendant une nouvelle demande.
- Voyant d'état réel du service (`GET /health`).
- Mention visible du caractère fictif des estimations.

| Variable | Rôle | Valeur |
|---|---|---|
| `VITE_API_URL` | URL de l'API **vue par le navigateur** | `http://localhost:8000` en développement, `/api` dans Docker |

`VITE_API_URL` est intégrée au code envoyé au navigateur : elle ne contient **aucun secret**, et jamais un nom de service Docker (`http://backend:8000`), inconnu du navigateur.

---

## Docker Compose

| Service | Contenu | Accès depuis le poste |
|---|---|---|
| `frontend` | build React/Vite servi par Nginx ; proxy `/api/` → `backend:8000` | http://localhost:8080 |
| `backend` | Python 3.12, FastAPI, pipeline Joblib, utilisateur non root | non publié (via `/api`) |
| `mongo` | MongoDB 7.0, volume `mongo_data` | `127.0.0.1:27017` uniquement |

- **Build de production** : le Dockerfile du frontend construit l'application avec Node.js, puis ne garde que les fichiers statiques dans Nginx (aucun serveur Vite).
- **Démarrage ordonné** par des contrôles de santé : `mongo` (ping) → `backend` (`/health` = modèle chargé) → `frontend` (`/nginx-health`). Un conteneur « démarré » n'est pas considéré comme « prêt » tant que son contrôle échoue.
- **Réseau interne** : l'API joint MongoDB par `mongodb://mongo:27017` ; le navigateur ne voit que `localhost:8080`.
- **Journal Nginx sans adresse IP** des visiteurs.

| Action | Commande |
|---|---|
| Lancer / reconstruire | `docker compose up --build -d --wait` |
| État des services | `docker compose ps` |
| Logs d'un service | `docker compose logs -f backend` |
| Arrêter (données conservées) | `docker compose down` |
| Tout supprimer, **données comprises** | `docker compose down -v` |

---

## Tests et intégration continue

### Tests backend

```bash
cd backend
source .venv/bin/activate
python -m pytest -v
```

26 tests avec le véritable artefact : santé, cas nominal, 12 entrées invalides (422), modèle jamais appelé sur une entrée invalide, modèle indisponible (503), erreur interne sans trace, journalisation (un document par requête, Date UTC, aucune donnée personnelle), panne et absence de MongoDB (503 sans secret), CORS. Les tests utilisent une collection simulée et s'exécutent sans Docker ; un test d'intégration utilise le vrai MongoDB lorsqu'il est disponible.

### GitHub Actions

Le workflow `.github/workflows/jurassic-wait-ci.yml` s'exécute sur chaque Pull Request vers `develop`, `preprod` ou `main` qui modifie `04-jurassic-wait/` :

| Job | Vérification |
|---|---|
| **Tests backend (pytest)** | Python 3.12, installation des dépendances, `pytest` avec un MongoDB de test isolé |
| **Build frontend (Vite)** | Node.js 22, `npm ci`, `npm run build` |

Aucun secret ni service cloud payant n'est nécessaire.

---

## Recette technique

La recette de bout en bout est automatisée par `scripts/recette.sh`, qui passe par le proxy Nginx comme un navigateur :

```bash
docker compose up --build -d --wait
bash scripts/recette.sh
```

| # | Contrôle | Résultat attendu |
|---|---|---|
| 1 | `docker compose ps` | `mongo`, `backend`, `frontend` : **healthy** |
| 2 | Page http://localhost:8080 | 200, trois attractions, aucune URL `backend:8000` dans le code du navigateur |
| 3 | `GET /api/health` | `{"status":"ok","model_version":"1.0.0"}` |
| 4 | `POST /api/predict` valide | 200, trois estimations ; **+1** document dans `prediction_logs`, identique à la réponse |
| 5 | `POST /api/predict` avec `hour: 99` | **422**, aucun document ajouté |
| 6 | `docker compose stop mongo` puis prédiction | **503** sans URI ; après `docker compose up -d --wait mongo` → 200 et log créé |
| 7 | `docker compose down` puis `up -d --wait` | 26 280 relevés et logs **conservés** |

Dernière exécution : **`RECETTE OK : tous les contrôles sont passés`**.

Vérification manuelle complémentaire sur http://localhost:8080 : soumettre un profil, comparer les trois durées affichées avec la réponse de `/api/predict` dans l'onglet Réseau des outils de développement, puis arrêter MongoDB et constater le message d'erreur et le bouton Réessayer.

---

## Workflow Git

| Branche | Rôle |
|---|---|
| `main` | Production : uniquement des versions validées et livrables |
| `preprod` | Recette : version candidate testée avant mise en production |
| `develop` | Intégration : reçoit les fonctionnalités terminées |
| `feature/*` | Travail en cours sur une fonctionnalité, créée depuis `develop` |

Cycle : `feature/*` → PR vers `develop` → PR `develop` → `preprod` (recette) → PR `preprod` → `main` (production).

- Aucun commit direct sur les branches durables.
- Chaque PR déclenche la CI ; on ne merge que lorsque les deux jobs sont verts.
- Les PR de promotion utilisent **« Create a merge commit »**, afin que les branches durables partagent le même historique.

---

## Limites

- **Données fictives** sur deux années seulement : chaque saison n'est vue qu'une fois à l'entraînement.
- **Estimations, pas des garanties** : le modèle ne connaît ni l'affluence réelle du jour, ni les pannes, ni les événements imprévus. Une MAE de test de 7,7 minutes est une moyenne ; certaines estimations sont plus éloignées.
- **Attente nulle** : fréquente par temps d'orage pour T-Rex Escape et Raptor River. L'historique ne distingue pas une file vide d'une attraction fermée ; l'interface le signale.
- **Pas de MAE de production** : les logs ne contiennent pas les temps d'attente observés après chaque prédiction.
- **Météo saisie par le visiteur** : aucune source météo externe dans la version de base.
- **MongoDB sans authentification** en local, port limité à `127.0.0.1` ; un déploiement réel exigerait des identifiants fournis par variables d'environnement.