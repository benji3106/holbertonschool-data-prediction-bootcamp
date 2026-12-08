# Dictionnaire des données - Jurassic Wait

Les trois fichiers de `raw/` contiennent des historiques synthétiques, une ligne par créneau horaire d'une attraction avant consolidation. Chaque historique couvre 730 jours (2023-01-01 à 2024-12-30 inclus), 12 créneaux de 9 h à 20 h. Après nettoyage : 8 760 observations par attraction, 26 280 au total.

| Champ | Type après nettoyage | Domaine |
|---|---|---|
| `date` | date | AAAA-MM-JJ ; convertir en datetime pour BSON |
| `day_of_week` | chaîne | Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday |
| `hour` | entier | 9 à 20 |
| `weather` | chaîne | Sunny, Cloudy, Rainy, Storm |
| `is_school_holiday` | entier | 0 ou 1 |
| `wait_time_minutes` | entier | >= 0, cible |
| `attraction_id` | chaîne | t_rex_escape, raptor_river, jurassic_safari (ajout ETL) |

Le nom du fichier identifie l'attraction. Le CSV brut contient des variations de casse et d'espaces dans la météo, dates AAAA-MM-JJ ou JJ/MM/AAAA, des `day_of_week` parfois vides (reconstructibles depuis une date valide), des doublons et des observations invalides. La clé unique après consolidation est (`attraction_id`, `date`, `hour`). Ne pas imputer la cible. Les dates BSON peuvent être représentées à minuit UTC ; l'heure est un champ séparé correspondant au créneau fictif du parc.

Les conditions météo et les vacances sont communes aux trois attractions. Les temps d'attente sont synthétiques et distincts : l'attraction aquatique réagit davantage à la météo, le safari familial davantage au week-end. Les vacances simulées ne sont pas un calendrier officiel. Les données ne sont pas des mesures réelles et ne permettent pas de garantir une prédiction future.
