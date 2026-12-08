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