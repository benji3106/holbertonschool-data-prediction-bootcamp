#!/usr/bin/env bash
# Recette technique de bout en bout de la stack Docker Compose Jurassic Wait.
# À lancer depuis 04-jurassic-wait/ :  bash scripts/recette.sh
# Prérequis : stack démarrée (docker compose up --build -d) et historical_waits déjà chargée.
set -uo pipefail

BASE_URL="${BASE_URL:-http://localhost:8080}"
DB="${MONGO_DB:-jurassic_park}"
VALID='{"day_of_week":"Saturday","hour":14,"weather":"Sunny","is_school_holiday":1}'
INVALID='{"day_of_week":"Saturday","hour":99,"weather":"Sunny","is_school_holiday":1}'
FAILURES=0

step() { printf '\n== %s\n' "$*"; }
ok()   { printf '  [OK] %s\n' "$*"; }
ko()   { printf '  [KO] %s\n' "$*"; FAILURES=$((FAILURES + 1)); }
mongo_eval() { docker compose exec -T mongo mongosh --quiet "$DB" --eval "$1"; }
log_count() { mongo_eval 'db.prediction_logs.countDocuments()' | tr -d '\r'; }
post_predict() {  # écrit le corps dans /tmp/jw_body.json et renvoie le code HTTP
  curl -s -o /tmp/jw_body.json -w '%{http_code}' -X POST "$BASE_URL/api/predict" \
    -H 'Content-Type: application/json' -d "$1" --max-time 20
}

step "1. Services démarrés et en bonne santé"
docker compose ps --format 'table {{.Service}}\t{{.Status}}'
for service in mongo backend frontend; do
  health=$(docker compose ps --format '{{.Health}}' "$service")
  [ "$health" = "healthy" ] && ok "$service : healthy" || ko "$service : ${health:-absent}"
done

step "2. Frontend servi par Nginx"
code=$(curl -s -o /tmp/jw_index.html -w '%{http_code}' "$BASE_URL/")
[ "$code" = "200" ] && grep -q "Jurassic Wait" /tmp/jw_index.html \
  && ok "GET / → 200 (page Jurassic Wait)" || ko "GET / → $code"
bundle=$(grep -oE '/assets/[^"]+\.js' /tmp/jw_index.html | head -1)
if curl -s "$BASE_URL$bundle" | grep -q "T-Rex Escape" \
   && curl -s "$BASE_URL$bundle" | grep -q "Raptor River" \
   && curl -s "$BASE_URL$bundle" | grep -q "Jurassic Safari"; then
  ok "les trois attractions sont présentes dans l'application"
else
  ko "attractions introuvables dans $bundle"
fi
curl -s "$BASE_URL$bundle" | grep -q "backend:8000" \
  && ko "le navigateur appellerait backend:8000" || ok "aucune URL interne Docker dans le code du navigateur"

step "3. API via le proxy /api"
health=$(curl -s "$BASE_URL/api/health")
echo "  $health"
echo "$health" | grep -q '"status":"ok"' && ok "GET /api/health → ok" || ko "GET /api/health"

step "4. Prédiction valide : 3 estimations et 1 document de log"
before=$(log_count)
code=$(post_predict "$VALID")
after=$(log_count)
echo "  $(cat /tmp/jw_body.json)"
[ "$code" = "200" ] && ok "POST /api/predict → 200" || ko "POST /api/predict → $code"
[ "$after" -eq $((before + 1)) ] && ok "prediction_logs : $before → $after (+1)" || ko "prediction_logs : $before → $after"
last=$(mongo_eval 'JSON.stringify(db.prediction_logs.find().sort({_id: -1}).limit(1).toArray()[0])')
python3 - "$last" <<'PY' && ok "log identique à la réponse HTTP (3 attractions, Date UTC)" || ko "log différent de la réponse"
import json, math, sys
response = json.load(open("/tmp/jw_body.json"))
log = json.loads(sys.argv[1])
api = {p["attraction_id"]: p["predicted_wait_time"] for p in response["predictions"]}
stored = {p["attraction_id"]: p["predicted_wait_time"] for p in log["predictions"]}
assert set(api) == set(stored) == {"t_rex_escape", "raptor_river", "jurassic_safari"}
assert all(math.isclose(api[k], stored[k], abs_tol=0.01) for k in api)
assert log["input"] == {"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1}
assert "$date" in log["timestamp_utc"] or isinstance(log["timestamp_utc"], str)
PY

step "5. Saisie invalide : 422 et aucun log"
before=$(log_count)
code=$(post_predict "$INVALID")
after=$(log_count)
[ "$code" = "422" ] && ok "hour=99 → 422" || ko "hour=99 → $code"
[ "$after" -eq "$before" ] && ok "prediction_logs inchangé ($after)" || ko "prediction_logs : $before → $after"

step "6. Panne MongoDB : 503, puis reprise"
docker compose stop mongo >/dev/null 2>&1
code=$(post_predict "$VALID")
echo "  $(cat /tmp/jw_body.json)"
[ "$code" = "503" ] && ok "MongoDB arrêté → 503" || ko "MongoDB arrêté → $code"
grep -q "mongodb://" /tmp/jw_body.json && ko "la réponse expose l'URI" || ok "aucune URI MongoDB dans la réponse"
docker compose up -d --wait mongo >/dev/null 2>&1
before=$(log_count)
code=$(post_predict "$VALID")
after=$(log_count)
[ "$code" = "200" ] && [ "$after" -eq $((before + 1)) ] \
  && ok "après rétablissement → 200 et log créé" || ko "après rétablissement → $code ($before → $after)"

step "7. Persistance après arrêt / redémarrage (sans supprimer le volume)"
hist_before=$(mongo_eval 'db.historical_waits.countDocuments()' | tr -d '\r')
logs_before=$(log_count)
docker compose down >/dev/null 2>&1
docker compose up -d --wait >/dev/null 2>&1
hist_after=$(mongo_eval 'db.historical_waits.countDocuments()' | tr -d '\r')
logs_after=$(log_count)
[ "$hist_after" = "$hist_before" ] && [ "$hist_after" -gt 0 ] \
  && ok "historical_waits : $hist_before → $hist_after" || ko "historical_waits : $hist_before → $hist_after"
[ "$logs_after" = "$logs_before" ] && ok "prediction_logs : $logs_before → $logs_after" || ko "prediction_logs : $logs_before → $logs_after"

printf '\n'
if [ "$FAILURES" -eq 0 ]; then echo "RECETTE OK : tous les contrôles sont passés"; else echo "RECETTE KO : $FAILURES contrôle(s) en échec"; exit 1; fi
