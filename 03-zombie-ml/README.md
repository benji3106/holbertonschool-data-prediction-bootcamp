# 03 — Survie à l’Apocalypse Zombie : Machine Learning & Classification

## Objectif
À partir de 1 000 observations fictives (âge, vitesse, arme, rations), préparer les données puis entraîner un modèle de classification capable de prédire l'étiquette `survived` (0 = mort, 1 = survivant). Le projet compare une régression logistique et un arbre de décision à une baseline, puis analyse leurs erreurs.

## Prérequis
- Python 3.10 à 3.13
- VS Code avec les extensions **Python** et **Jupyter**
- Git

## Installation
```bash
git clone <url-du-depot>
cd holbertonschool-data-prediction-bootcamp/03-zombie-ml
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check              # aucun conflit attendu
```

| Outil | Version |
|---|---|
| Python | 3.12.3 |
| pandas | 2.3.3 |
| scikit-learn | 1.9.1 |
| Matplotlib | 3.11.2 |
| Seaborn | 0.13.2 |

## Lancement
1. Ouvrir le dossier `03-zombie-ml` dans VS Code.
2. Ouvrir `notebooks/03_machine_learning.ipynb`.
3. Sélectionner le noyau Python du `.venv` (en haut à droite du notebook).
4. Lancer **Restart & Run All**.

## Structure
```
03-zombie-ml/
├── data/
│   ├── zombie_survival.csv        # données fournies, non modifiées
│   └── dictionnaire_donnees.md
├── notebooks/
│   └── 03_machine_learning.ipynb
├── requirements.txt
├── .gitignore
└── README.md
```

## Limites du modèle
- Les 1 000 observations et le scénario sont **entièrement fictifs**.
- Une prédiction de classe (0 ou 1) **n'est pas une probabilité réelle de survie**.
- Un bon score sur ce jeu de données **ne prouve pas** que le modèle fonctionnerait dans la réalité.
- Les associations observées (arme, vitesse, rations…) **ne démontrent pas de causalité**.
- Ce projet sert à découvrir le Machine Learning et ses limites, **pas à prendre des décisions concernant de vraies personnes**.