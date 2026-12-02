# 02 - E-Sport Analytics

Analyse des performances de joueurs professionnels d'e-sport (popularité et
résultats des classes, lien salaire / performance, relations entre indicateurs)
avec pandas, Matplotlib et Seaborn.

## Prérequis

- Python 3.10 à 3.13 (testé avec Python 3.12.3)
- VS Code avec les extensions Python et Jupyter (ou JupyterLab)

## Installation

```bash
git clone https://github.com/benji3106/holbertonschool-data-prediction-bootcamp.git
cd holbertonschool-data-prediction-bootcamp/02-esport-analytics
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python -m pip check
```

## Lancement

- **VS Code** : ouvrir `notebooks/02_esport_analysis.ipynb`, cliquer sur
  « Sélectionner le noyau » → *Environnements Python* → `.venv`.
- **JupyterLab** : `jupyter lab notebooks/02_esport_analysis.ipynb`

Exécuter avec *Restart & Run All*.

## Dépendances

| Paquet     | Version |
|------------|---------|
| pandas     |  7.4.0  |
| matplotlib |  4.6.6  |
| seaborn    |  3.11.2 |
| jupyterlab |  3.1.2  |
| ipykernel  |  0.13.2 |

## Données (`data/`)

Données fictives, à ne pas modifier.

| Fichier | Lignes × colonnes | Une ligne = | Colonnes |
|---|---|---|---|
| `esport_players.csv` | 50 × 4 | un joueur | `player_id`, `pseudo`, `team`, `salary_usd` |
| `esport_matches.csv` | 800 × 8 | la performance d'un joueur dans un match | `match_id`, `player_id`, `champion`, `division`, `kills`, `deaths`, `damage`, `win` |
| `dictionnaire_donnees.md` | — | signification des champs et limites | — |

Les deux tables se relient par `player_id` (un joueur → plusieurs performances).

Limites : un même joueur apparaît plusieurs fois dans `esport_matches.csv` ;
`salary_usd` est un salaire par joueur, de période non précisée.

## Structure

```
02-esport-analytics/
├── data/
├── notebooks/
│   └── 02_esport_analysis.ipynb
├── .gitignore
├── requirements.txt
└── README.md
```