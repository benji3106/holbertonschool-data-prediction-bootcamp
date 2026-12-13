"""API Jurassic Wait : estimation des temps d'attente des trois attractions."""

import logging
import math
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
logger = logging.getLogger("jurassic_wait.api")

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "assets" / "jurassic_model.joblib"
MODEL_PATH = Path(os.getenv("MODEL_PATH", DEFAULT_MODEL_PATH))

ATTRACTIONS = ("t_rex_escape", "raptor_river", "jurassic_safari")
EXPECTED_FEATURES = {"attraction_id", "day_of_week", "hour", "weather", "is_school_holiday"}
REQUIRED_KEYS = {"pipeline", "feature_columns", "model_name", "model_version"}

DayOfWeek = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
Weather = Literal["Sunny", "Cloudy", "Rainy", "Storm"]
AttractionId = Literal["t_rex_escape", "raptor_river", "jurassic_safari"]


# ---------------------------------------------------------------------------
# Contrats de données
# ---------------------------------------------------------------------------
class PredictionRequest(BaseModel):
    """Conditions de visite communes aux trois attractions."""

    model_config = ConfigDict(
        extra="forbid",  # aucun champ supplémentaire
        strict=True,     # pas de conversion implicite : "14", 14.0 ou true sont refusés
        json_schema_extra={
            "examples": [
                {"day_of_week": "Saturday", "hour": 14, "weather": "Sunny", "is_school_holiday": 1}
            ]
        },
    )

    day_of_week: DayOfWeek
    hour: int = Field(ge=9, le=20, description="Heure entière d'ouverture, de 9 à 20")
    weather: Weather
    is_school_holiday: int = Field(ge=0, le=1, description="1 pendant les vacances scolaires, sinon 0")


class AttractionPrediction(BaseModel):
    attraction_id: AttractionId
    predicted_wait_time: float = Field(ge=0, description="Temps d'attente estimé, en minutes")


class PredictionResponse(BaseModel):
    predictions: list[AttractionPrediction]
    model_name: str
    model_version: str


class HealthResponse(BaseModel):
    status: str
    model_version: str | None


# ---------------------------------------------------------------------------
# Chargement du modèle au démarrage
# ---------------------------------------------------------------------------
def load_artifact(path: Path) -> dict:
    """Charge l'artefact Joblib et vérifie qu'il est exploitable."""
    artifact = joblib.load(path)
    if not isinstance(artifact, dict):
        raise ValueError("L'artefact n'est pas un dictionnaire")
    missing = REQUIRED_KEYS - artifact.keys()
    if missing:
        raise ValueError(f"Clés manquantes dans l'artefact : {sorted(missing)}")
    if set(artifact["feature_columns"]) != EXPECTED_FEATURES:
        raise ValueError(f"Colonnes inattendues : {artifact['feature_columns']}")
    if not str(artifact["model_version"]).strip():
        raise ValueError("model_version est vide")
    return artifact


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.artifact = None
    try:
        app.state.artifact = load_artifact(MODEL_PATH)
        logger.info(
            "Modèle chargé : %s v%s (%s)",
            app.state.artifact["model_name"], app.state.artifact["model_version"], MODEL_PATH,
        )
    except Exception:
        # Le serveur démarre quand même : /health signalera l'indisponibilité
        logger.exception("Impossible de charger le modèle depuis %s", MODEL_PATH)
    yield
    app.state.artifact = None


app = FastAPI(
    title="Jurassic Wait API",
    description="Estimation des temps d'attente des attractions du parc (estimations, non garanties).",
    version="1.0.0",
    lifespan=lifespan,
)


def get_artifact(request: Request) -> dict:
    artifact = getattr(request.app.state, "artifact", None)
    if artifact is None:
        raise HTTPException(status_code=503, detail="Le modèle de prédiction est indisponible.")
    return artifact


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}})
def health(request: Request):
    artifact = getattr(request.app.state, "artifact", None)
    if artifact is None:
        return JSONResponse(status_code=503, content={"status": "unavailable", "model_version": None})
    return HealthResponse(status="ok", model_version=str(artifact["model_version"]))


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest, request: Request) -> PredictionResponse:
    artifact = get_artifact(request)

    # Une ligne par attraction, colonnes dans l'ordre exact de l'entraînement
    features = pd.DataFrame(
        [{"attraction_id": attraction, **payload.model_dump()} for attraction in ATTRACTIONS]
    )[artifact["feature_columns"]]

    try:
        raw_predictions = artifact["pipeline"].predict(features)
    except Exception:
        logger.exception("Échec du calcul de prédiction")
        raise HTTPException(status_code=500, detail="Erreur interne lors du calcul de la prédiction.")

    predictions = []
    for attraction, value in zip(ATTRACTIONS, raw_predictions):
        value = float(value)
        if not math.isfinite(value):
            logger.error("Prédiction non finie pour %s : %r", attraction, value)
            raise HTTPException(status_code=500, detail="Erreur interne lors du calcul de la prédiction.")
        predictions.append(
            AttractionPrediction(attraction_id=attraction, predicted_wait_time=max(value, 0.0))
        )

    return PredictionResponse(
        predictions=predictions,
        model_name=str(artifact["model_name"]),
        model_version=str(artifact["model_version"]),
    )