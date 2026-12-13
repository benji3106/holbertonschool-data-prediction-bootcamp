"""Tests HTTP de l'API Jurassic Wait, avec le véritable artefact du modèle."""

import math

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from main import ATTRACTIONS, MODEL_PATH, app

VALID_PAYLOAD = {"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1}


@pytest.fixture(scope="module")
def client():
    # Le bloc "with" déclenche le lifespan, donc le chargement du modèle
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def artifact():
    return joblib.load(MODEL_PATH)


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
def test_predict_invalid_request_returns_422(client, payload):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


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