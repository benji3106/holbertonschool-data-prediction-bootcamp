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

## Résultats et limites du modèle

Sur le jeu test (200 fiches, dont 58 survivants) :

| Modèle | Accuracy | Rappel des survivants |
|---|---|---|
| Baseline (toujours « mort ») | 0,71 | 0,00 |
| Régression logistique (retenue) | 0,74 | 0,48 |
| Arbre de décision | 0,66 | 0,45 |

- Les 1 000 observations et le scénario sont **entièrement fictifs**.
- Le modèle retenu ne retrouve que 28 survivants sur 58 et produit 22 faux positifs.
- L'arbre de décision sans limite de profondeur surapprend (100 % sur le train, 66 % sur le test).
- Le jeu test, limité à 200 fiches, a aussi servi à choisir le modèle : les scores ne sont pas une mesure indépendante.
- Une prédiction de classe **n'est pas une probabilité réelle de survie**, et les associations observées **ne démontrent pas de causalité**.
- Ce projet sert à découvrir le Machine Learning, **pas à prendre des décisions concernant de vraies personnes**.