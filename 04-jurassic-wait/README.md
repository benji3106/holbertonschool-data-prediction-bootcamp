# Jurassic Wait - Predictive Analytics & Fullstack Deployment

Application web qui estime les temps d'attente des trois attractions du parc fictif
Jurassic Wait (T-Rex Escape, Raptor River, Jurassic Safari) à partir de deux ans d'historique.

> Données et parc entièrement fictifs. Les estimations ne garantissent pas des temps réels.

## Architecture

| Composant | Technologies | Dossier |
|---|---|---|
| Pipeline data / ML | pandas, PyMongo, scikit-learn, Jupyter | `model_pipeline/` |
| API | FastAPI, Pydantic | `backend/` *(à venir)* |
| Interface | React, Vite, Tailwind CSS | `frontend/` *(à venir)* |
| Base de données | MongoDB 7 (Docker) | service `mongo` |

## Prérequis

- Python 3.11 ou 3.12
- Docker et Docker Compose v2
- Git
- VS Code + extensions Python et Jupyter (recommandé)
- Node.js / npm *(pour le frontend, tâches suivantes)*

## Installation

Toutes les commandes partent du dossier `04-jurassic-wait/`.

### 1. Variables d'environnement

```bash
cp .env.example .env
```

| Variable | Rôle | Valeur locale |
|---|---|---|
| `MONGO_URI` | Chaîne de connexion MongoDB | `mongodb://localhost:27017` |
| `MONGO_DB` | Nom de la base | `jurassic_park` |

### 2. Démarrer MongoDB

```bash
docker compose up -d
docker compose ps          # mongo doit être "Up (healthy)"
```

- Le port 27017 n'est publié que sur `127.0.0.1` (inaccessible depuis le réseau).
- Les données sont conservées dans le volume `mongo_data`.
- Arrêt : `docker compose down` · Réinitialisation complète : `docker compose down -v`.

### 3. Environnement Python du pipeline

```bash
cd model_pipeline
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pip check
python -m ipykernel install --user --name jurassic-wait --display-name "Python (jurassic-wait)"
```

### 4. Ouvrir le notebook

Ouvrir `model_pipeline/notebook_pipeline.ipynb` dans VS Code, sélectionner le noyau
`model_pipeline/.venv` (ou « Python (jurassic-wait) »), puis **Restart & Run All**.
La section 0 affiche les versions et vérifie la connexion MongoDB.

## Données

Les trois historiques bruts (`model_pipeline/data/raw/`) ne sont jamais modifiés.
Description des champs : `model_pipeline/data/dictionnaire_donnees.md`.

## Workflow Git

| Branche | Rôle |
|---|---|
| `main` | Production : uniquement des versions validées et livrables |
| `preprod` | Recette : version candidate testée avant mise en production |
| `develop` | Intégration : reçoit les fonctionnalités terminées |
| `feature/*` | Travail en cours sur une fonctionnalité, créée depuis `develop` |

Cycle : `feature/*` → PR vers `develop` → PR `develop` → `preprod` (recette) → PR `preprod` → `main` (production).
Aucun commit direct sur les branches durables.

## API de prédiction (backend)

API FastAPI qui charge au démarrage le pipeline entraîné (`backend/assets/jurassic_model.joblib`) et estime les temps d'attente des trois attractions. Aucun entraînement n'est lancé par l'API.

## Journalisation des prédictions

Chaque réponse réussie de `POST /predict` crée **un document** dans `jurassic_park.prediction_logs` (collection distincte de `historical_waits`) :

```json
{
  "input": {"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1},
  "predictions": [
    {"attraction_id": "t_rex_escape", "predicted_wait_time": 115.9},
    {"attraction_id": "raptor_river", "predicted_wait_time": 86.3},
    {"attraction_id": "jurassic_safari", "predicted_wait_time": 77.9}
  ],
  "model_name": "Random Forest",
  "model_version": "1.0.0",
  "timestamp_utc": ISODate("…")
}
```

- **Configuration** : variable `MONGO_URI` (voir `.env.example`) — `mongodb://localhost:27017` en local, `mongodb://mongo:27017` dans Docker Compose. Aucune URI n'est codée en dur.
- **Données personnelles** : aucune. Ni adresse IP, ni en-têtes, ni identité : seulement les conditions de visite, les estimations et la version du modèle.
- **Requête invalide (422)** : rejetée avant le calcul, jamais journalisée.
- **Panne de MongoDB** : l'API répond **503** (« Journal des prédictions indisponible : la prédiction n'a pas été enregistrée ») sans renvoyer de prédiction. Le détail technique est écrit dans les logs du serveur, sans la chaîne de connexion. Dès que la base revient, la journalisation reprend sans redémarrer l'API.

### Ce que les logs permettent — et ne permettent pas — de suivre

**Ils permettent** de retrouver chaque prévision consultée (quelles conditions, quelles estimations, à quel moment, avec quelle version du modèle), de mesurer l'usage du service (volume de demandes, conditions les plus consultées) et de comparer les prédictions avant et après un changement de version.

**Ils ne permettent pas** de mesurer la précision réelle du modèle : ils contiennent des **estimations**, pas les temps d'attente **réellement observés** ensuite. Sans cette vérité terrain associée à chaque prédiction, on ne peut pas calculer de MAE de production, ni détecter une dégradation du modèle dans le temps.

### Installation et lancement

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Documentation interactive : http://127.0.0.1:8000/docs

### Routes

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/health` | `200 {"status": "ok", "model_version": "..."}` si le modèle est chargé, sinon `503` |
| POST | `/predict` | Estimations des trois attractions pour des conditions de visite |

### Contrat de `/predict`

| Champ | Valeurs acceptées |
|---|---|
| `day_of_week` | `Monday` … `Sunday` |
| `hour` | entier de 9 à 20 |
| `weather` | `Sunny`, `Cloudy`, `Rainy`, `Storm` |
| `is_school_holiday` | entier `0` ou `1` |

Tout champ supplémentaire, valeur hors contrat ou mauvais type est rejeté avec **422**, sans appel au modèle.

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1}'
```

Réponse : `predictions` (trois objets `attraction_id` / `predicted_wait_time` en minutes), `model_name`, `model_version`.

> Les estimations sont des ordres de grandeur issus de l'historique, pas des temps d'attente garantis.

### Tests

```bash
cd backend
python -m pytest -v
```

La variable d'environnement `MODEL_PATH` permet de charger un autre artefact (par défaut : `assets/jurassic_model.joblib`).

## Frontend (React, Vite, Tailwind CSS)

Interface visiteur : formulaire des conditions de visite et estimations des trois attractions, appelées sur l'API FastAPI.

### Lancement local

Prérequis : Node.js 20.19+ (ou 22.12+), API démarrée sur http://localhost:8000.

```bash
cd frontend
npm ci
npm run dev          # http://localhost:5173
npm run build        # build de production dans frontend/dist
```

### Configuration

| Variable | Où | Rôle | Valeur locale |
|---|---|---|---|
| `VITE_API_URL` | `frontend/.env` (optionnel) | URL de l'API **vue par le navigateur** | `http://localhost:8000` (par défaut) |
| `CORS_ORIGINS` | `.env` racine (API) | Origines autorisées à appeler l'API | `http://localhost:5173,http://127.0.0.1:5173` |

- `VITE_API_URL` est intégrée au code envoyé au navigateur : elle ne doit contenir **aucun secret**, et jamais un nom de service Docker (`http://backend:8000`), inconnu du navigateur.
- Le CORS est limité à une liste explicite d'origines ; `*` n'est pas accepté.

### Utilisation

1. Choisir le jour, l'heure (9 h – 20 h), la météo et la période (vacances ou non).
2. Cliquer sur **Estimer les temps d'attente** : une requête `POST /predict` est envoyée.
3. Les trois estimations s'affichent ; l'attente la plus courte est mise en avant.

En cas d'API injoignable, de réponse trop lente (10 s) ou d'erreur HTTP (422, 503), un message explique le problème et un bouton **Réessayer** permet de relancer la demande. Les estimations proviennent d'un modèle entraîné sur des données fictives et ne garantissent pas l'attente réelle.