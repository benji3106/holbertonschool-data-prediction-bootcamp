# Dictionnaire des données

| CSV | Colonne | Signification |
|---|---|---|
| `esport_players.csv` | `player_id` | Identifiant unique du joueur |
| | `pseudo` | Pseudonyme fictif |
| | `team` | Équipe du joueur |
| | `salary_usd` | Montant de rémunération fictif en USD ; périodicité non précisée |
| `esport_matches.csv` | `match_id` | Identifiant unique de l'observation (pas une rencontre collective complète) |
| | `player_id` | Référence au joueur de `esport_players.csv` |
| | `champion` | Classe de personnage jouée : six catégories |
| | `division` | `Pro` ou `Amateur` |
| | `kills` | Éliminations |
| | `deaths` | Morts |
| | `damage` | Dégâts infligés |
| | `win` | Résultat observé, 1 si victoire, 0 sinon |

**Limite de lecture :** un joueur peut apparaître sur plusieurs observations, et son salaire est répété sur ces lignes après jointure. Ne présentez pas ces observations répétées comme autant de salaires ou de joueurs indépendants. Le jeu ne contient ni assists, ni dates de match, ni identifiant partagé d'une rencontre d'équipe complète.
