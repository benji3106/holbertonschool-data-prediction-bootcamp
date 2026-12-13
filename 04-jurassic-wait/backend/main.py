"""API Jurassic Wait : estimation des temps d'attente des trois attractions."""

import logging
import math
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from dotenv import find_dotenv, load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

# Charge le .env du projet s'il existe (développement local).
# Les variables déjà définies (Docker, CI) restent prioritaires.
load_dotenv(find_dotenv(usecwd=True), override=False)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
logger = logging.getLogger("jurassic_wait.api")

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "assets" / "jurassic_model.joblib"
MODEL_PATH = Path(os.getenv("MODEL_PATH", DEFAULT_MODEL_PATH))
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB", "jurassic_park")
LOGS_COLLECTION = "prediction_logs"

# Origines (navigateur) autorisées à appeler l'API : liste explicite, jamais "*"
DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
CORS_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip() and origin.strip() != "*"
]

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
# Ressources chargées au démarrage : modèle et connexion MongoDB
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


def connect_prediction_logs(uri: str | None) -> tuple[MongoClient | None, Collection | None]:
    """Prépare la collection de journalisation. Ne journalise jamais l'URI (elle peut contenir un mot de passe)."""
    if not uri:
        logger.error("MONGO_URI n'est pas définie : la journalisation des prédictions est indisponible")
        return None, None
    try:
        # Délais courts : une base en panne doit produire une erreur rapide, pas un blocage de 30 s
        client = MongoClient(uri, serverSelectionTimeoutMS=2000, connectTimeoutMS=2000, socketTimeoutMS=5000)
    except Exception as exc:  # URI mal formée, option inconnue...
        logger.error("Configuration MongoDB invalide (%s)", type(exc).__name__)
        return None, None

    collection = client[MONGO_DB][LOGS_COLLECTION]
    try:
        # Index utile pour consulter les logs par période (tableau de bord Advanced)
        collection.create_index([("timestamp_utc", ASCENDING)], name="timestamp_utc_1")
        logger.info("Journalisation MongoDB prête : %s.%s", MONGO_DB, LOGS_COLLECTION)
    except PyMongoError as exc:
        # La base peut revenir plus tard : chaque requête retentera l'écriture
        logger.warning("MongoDB injoignable au démarrage (%s) ; nouvel essai à chaque prédiction", type(exc).__name__)
    return client, collection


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

    mongo_client, app.state.prediction_logs = connect_prediction_logs(MONGO_URI)
    yield
    app.state.artifact = None
    app.state.prediction_logs = None
    if mongo_client is not None:
        mongo_client.close()


app = FastAPI(
    title="Jurassic Wait API",
    description="Estimation des temps d'attente des attractions du parc (estimations, non garanties).",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
)


def get_artifact(request: Request) -> dict:
    artifact = getattr(request.app.state, "artifact", None)
    if artifact is None:
        raise HTTPException(status_code=503, detail="Le modèle de prédiction est indisponible.")
    return artifact


def get_prediction_logs(request: Request) -> Collection | None:
    """Dépendance remplaçable dans les tests."""
    return getattr(request.app.state, "prediction_logs", None)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.get("/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}})
def health(request: Request):
    artifact = getattr(request.app.state, "artifact", None)
    if artifact is None:
        return JSONResponse(status_code=503, content={"status": "unavailable", "model_version": None})
    return HealthResponse(status="ok", model_version=str(artifact["model_version"]))


@app.post(
    "/predict",
    response_model=PredictionResponse,
    responses={503: {"description": "Modèle ou journal des prédictions indisponible"}},
)
def predict(
    payload: PredictionRequest,
    request: Request,
    prediction_logs: Collection | None = Depends(get_prediction_logs),
) -> PredictionResponse:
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

    response = PredictionResponse(
        predictions=predictions,
        model_name=str(artifact["model_name"]),
        model_version=str(artifact["model_version"]),
    )

    # Journalisation : uniquement les conditions reçues et le résultat, aucune donnée sur le visiteur
    if prediction_logs is None:
        raise HTTPException(
            status_code=503,
            detail="Journal des prédictions indisponible : la prédiction n'a pas été enregistrée. Réessayez plus tard.",
        )
    log_document = {
        "input": payload.model_dump(),
        "predictions": [p.model_dump() for p in response.predictions],
        "model_name": response.model_name,
        "model_version": response.model_version,
        "timestamp_utc": datetime.now(timezone.utc),  # → Date BSON (UTC)
    }
    try:
        prediction_logs.insert_one(log_document)
    except PyMongoError as exc:
        logger.error("Échec de l'écriture dans %s (%s : %s)", LOGS_COLLECTION, type(exc).__name__, exc)
        raise HTTPException(
            status_code=503,
            detail="Journal des prédictions indisponible : la prédiction n'a pas été enregistrée. Réessayez plus tard.",
        )

    return response