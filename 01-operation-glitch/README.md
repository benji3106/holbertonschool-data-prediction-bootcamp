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