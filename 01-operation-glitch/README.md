# Opération Glitch — Restauration du catalogue Retro-Glitch Corp

Pipeline ETL : nettoyage du catalogue `data/retro_games_corrupted.csv`
avec pandas dans Jupyter, puis chargement dans MongoDB.

## Prérequis

- Python 3.10 à 3.13
- VS Code avec les extensions **Python** et **Jupyter**
- Docker avec Compose (à partir de la tâche 8)

## Installation

### macOS / Linux / WSL

```bash
git clone https://github.com/<utilisateur>/holbertonschool-data-prediction-bootcamp.git
cd holbertonschool-data-prediction-bootcamp/01-operation-glitch
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Windows (PowerShell)

```powershell
git clone https://github.com/<utilisateur>/holbertonschool-data-prediction-bootcamp.git
cd holbertonschool-data-prediction-bootcamp\01-operation-glitch
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> Si PowerShell bloque l'activation :
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Ouvrir le notebook

1. Ouvrir le dossier `01-operation-glitch` dans VS Code : `code .`
2. Ouvrir `notebooks/01_data_cleaning.ipynb`
3. **Select Kernel** → **Python Environments** → choisir `.venv`
4. Exécuter la première cellule : `sys.executable` doit pointer vers `.venv`

## Structure

```
01-operation-glitch/
├── data/
│   └── retro_games_corrupted.csv   # source fournie, ne pas modifier
├── notebooks/
│   └── 01_data_cleaning.ipynb
├── assets/captures/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Chargement dans MongoD

### Démarrer MongoDB

Depuis le dossier `01-operation-glitch` :

```bash
docker compose up -d
docker compose ps        # le service mongodb doit être "Up" avec 127.0.0.1:27017->27017/tcp
```

> ⚠️ Si un MongoDB est déjà installé localement et écoute sur le port 27017, arrêtez-le avant
> (`sudo systemctl stop mongod` sous Linux/WSL), sinon le conteneur ne pourra pas publier son port.

### Installer la dépendance Python

`pymongo` est listé dans `requirements.txt` :

```bash
pip install -r requirements.txt
```

### Charger les données

Exécutez le notebook `notebooks/01_data_cleaning.ipynb` jusqu'à la section **8. Chargement MongoDB**.
Les documents sont chargés dans la base `retro_games`, collection `clean_games`.
Le chargement est rejouable : la collection est vidée puis remplie à chaque exécution.

### Consulter les données

Dans **MongoDB Compass**, connectez-vous à `mongodb://localhost:27017`,
puis ouvrez `retro_games` → `clean_games` → onglet **Documents**.

### Arrêter MongoDB

```bash
docker compose stop
```