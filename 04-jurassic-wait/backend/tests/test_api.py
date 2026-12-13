"""Tests HTTP de l'API Jurassic Wait, avec le véritable artefact du modèle."""

import math
import os
from datetime import datetime, timedelta, timezone

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError

from main import ATTRACTIONS, MODEL_PATH, app, get_prediction_logs

VALID_PAYLOAD = {"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1}
FORBIDDEN_KEYS = {"ip", "client_ip", "email", "name", "user_id", "geolocation", "authorization", "cookie", "headers"}


class FakeLogCollection:
    """Remplace la collection MongoDB : garde les documents en mémoire."""

    def __init__(self):
        self.documents = []

    def insert_one(self, document):
        self.documents.append(dict(document))


class BrokenLogCollection:
    """Simule une base MongoDB indisponible."""

    def insert_one(self, document):
        raise ServerSelectionTimeoutError("mongodb://admin:s3cr3t@mongo:27017 : connexion refusée")


@pytest.fixture(scope="module")
def client():
    # Le bloc "with" déclenche le lifespan, donc le chargement du modèle
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def artifact():
    return joblib.load(MODEL_PATH)


@pytest.fixture(autouse=True)
def fake_logs():
    """Par défaut, chaque test journalise dans une collection en mémoire (pas besoin de MongoDB)."""
    logs = FakeLogCollection()
    app.dependency_overrides[get_prediction_logs] = lambda: logs
    yield logs
    app.dependency_overrides.pop(get_prediction_logs, None)


@pytest.fixture
def replace_artifact(client):
    """Remplace temporairement l'artefact chargé, puis restaure l'original."""
    original = client.app.state.artifact

    def _replace(new_artifact):
        client.app.state.artifact = new_artifact

    yield _replace
    client.app.state.artifact = original


# ----------------------------------------------------------------- /health
def test_health_ok(client, artifact):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_version": str(artifact["model_version"])}


def test_health_not_ok_without_model(client, replace_artifact):
    replace_artifact(None)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["status"] != "ok"


# ---------------------------------------------------------------- /predict
def test_predict_valid_request(client, artifact):
    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 200

    body = response.json()
    assert set(body) == {"predictions", "model_name", "model_version"}
    assert body["model_name"] == artifact["model_name"]
    assert body["model_version"] == str(artifact["model_version"])

    predictions = {p["attraction_id"]: p["predicted_wait_time"] for p in body["predictions"]}
    assert set(predictions) == set(ATTRACTIONS)
    assert len(body["predictions"]) == 3
    for item in body["predictions"]:
        assert set(item) == {"attraction_id", "predicted_wait_time"}

    # Les valeurs viennent bien du pipeline sauvegardé
    expected = artifact["pipeline"].predict(
        pd.DataFrame([{"attraction_id": a, **VALID_PAYLOAD} for a in ATTRACTIONS])[artifact["feature_columns"]]
    )
    for attraction, value in zip(ATTRACTIONS, expected):
        got = predictions[attraction]
        assert isinstance(got, float)
        assert math.isfinite(got) and got >= 0
        assert got == pytest.approx(max(float(value), 0.0))


def test_predict_depends_on_conditions(client):
    calm = client.post("/predict", json={**VALID_PAYLOAD, "hour": 9, "weather": "Storm", "is_school_holiday": 0})
    busy = client.post("/predict", json=VALID_PAYLOAD)
    assert calm.status_code == busy.status_code == 200
    assert calm.json()["predictions"] != busy.json()["predictions"]


@pytest.mark.parametrize(
    "payload",
    [
        {**VALID_PAYLOAD, "hour": 99},                    # heure hors plage
        {**VALID_PAYLOAD, "hour": 8},                     # avant l'ouverture
        {**VALID_PAYLOAD, "hour": "14"},                  # mauvais type
        {**VALID_PAYLOAD, "hour": 14.5},                  # pas un entier
        {**VALID_PAYLOAD, "weather": "Snowy"},            # météo hors contrat
        {**VALID_PAYLOAD, "day_of_week": "saturday"},     # casse incorrecte
        {**VALID_PAYLOAD, "day_of_week": "Funday"},       # jour inexistant
        {**VALID_PAYLOAD, "is_school_holiday": 2},        # ni 0 ni 1
        {**VALID_PAYLOAD, "is_school_holiday": True},     # booléen refusé
        {**VALID_PAYLOAD, "attraction_id": "t_rex_escape"},  # champ supplémentaire
        {k: v for k, v in VALID_PAYLOAD.items() if k != "weather"},  # champ manquant
        {},                                               # corps vide
    ],
)
def test_predict_invalid_request_returns_422(client, payload, fake_logs):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert fake_logs.documents == [], "Une requête rejetée ne doit pas être journalisée"


def test_invalid_request_does_not_call_model(client, replace_artifact, artifact):
    class ExplodingPipeline:
        def predict(self, X):
            raise AssertionError("Le modèle ne doit pas être appelé")

    replace_artifact({**artifact, "pipeline": ExplodingPipeline()})
    response = client.post("/predict", json={**VALID_PAYLOAD, "hour": 99})
    assert response.status_code == 422


def test_predict_without_model_returns_503(client, replace_artifact):
    replace_artifact(None)
    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 503
    assert "Traceback" not in response.text


def test_model_error_hides_trace(client, replace_artifact, artifact):
    class BrokenPipeline:
        def predict(self, X):
            raise RuntimeError("détail interne secret")

    replace_artifact({**artifact, "pipeline": BrokenPipeline()})
    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 500
    assert "secret" not in response.text and "Traceback" not in response.text


# ------------------------------------------------------- journalisation
def test_valid_prediction_is_logged_once(client, fake_logs):
    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 200
    assert len(fake_logs.documents) == 1

    document = fake_logs.documents[0]
    body = response.json()
    assert set(document) == {"input", "predictions", "model_name", "model_version", "timestamp_utc"}
    assert document["input"] == VALID_PAYLOAD
    assert document["predictions"] == body["predictions"]
    assert (document["model_name"], document["model_version"]) == (body["model_name"], body["model_version"])

    timestamp = document["timestamp_utc"]
    assert isinstance(timestamp, datetime), "timestamp_utc doit être une date, pas une chaîne"
    assert timestamp.utcoffset() == timedelta(0), "timestamp_utc doit être en UTC"
    assert abs(datetime.now(timezone.utc) - timestamp) < timedelta(minutes=1)
    assert not FORBIDDEN_KEYS & set(document)


def test_one_document_per_valid_request(client, fake_logs):
    for hour in (10, 15):
        assert client.post("/predict", json={**VALID_PAYLOAD, "hour": hour}).status_code == 200
    assert len(fake_logs.documents) == 2
    assert [d["input"]["hour"] for d in fake_logs.documents] == [10, 15]


def test_mongodb_down_returns_503_without_secret(client):
    app.dependency_overrides[get_prediction_logs] = lambda: BrokenLogCollection()
    response = client.post("/predict", json=VALID_PAYLOAD)

    assert response.status_code == 503
    body = response.json()
    assert "predictions" not in body, "Aucune prédiction ne doit être annoncée comme réussie"
    assert "journal" in body["detail"].lower()
    for secret in ("mongodb://", "s3cr3t", "admin", "Traceback"):
        assert secret not in response.text


def test_mongodb_not_configured_returns_503(client):
    app.dependency_overrides[get_prediction_logs] = lambda: None
    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 503
    assert "predictions" not in response.json()


# --------------------------------------------- intégration avec MongoDB réel
def _real_logs_collection():
    uri = os.getenv("TEST_MONGO_URI", "mongodb://127.0.0.1:27017")
    try:
        mongo = MongoClient(uri, serverSelectionTimeoutMS=1000)
        mongo.admin.command("ping")
    except PyMongoError:
        return None
    return mongo[os.getenv("MONGO_DB", "jurassic_park")]["prediction_logs"]


@pytest.mark.skipif(_real_logs_collection() is None, reason="MongoDB local non démarré")
def test_real_mongodb_logging(client):
    app.dependency_overrides.pop(get_prediction_logs, None)  # vraie collection de l'API
    if client.app.state.prediction_logs is None:
        pytest.skip("MONGO_URI non configurée pour l'API")

    collection = _real_logs_collection()
    before = collection.count_documents({})

    assert client.post("/predict", json={**VALID_PAYLOAD, "hour": 99}).status_code == 422
    assert collection.count_documents({}) == before

    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 200
    assert collection.count_documents({}) == before + 1

    document = collection.find_one(sort=[("_id", -1)])
    assert document["input"] == VALID_PAYLOAD
    assert isinstance(document["timestamp_utc"], datetime)  # vraie Date BSON


# ---------------------------------------------------------------- CORS
def test_cors_allows_local_frontend(client):
    response = client.options(
        "/predict",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "content-type"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_rejects_unknown_origin(client):
    response = client.options(
        "/predict",
        headers={"Origin": "https://site-malveillant.example", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("access-control-allow-origin") is None
