import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CORS_ALLOW_CREDENTIALS, CORS_ORIGIN_REGEX, CORS_ORIGINS, UPLOADS_DIR
from app.database.db import db_session, get_active_dataset_id, init_db
from app.routes import (
    clusters,
    complaints,
    dashboard,
    datasets,
    evaluation,
    exports,
    geo,
    health,
    priority,
    semantic,
)
from app.services.dataset_service import seed_synthetic_dataset
from app.services.embedding_service import ModelUnavailableError, embedding_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("civicsense")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite schema and ensure a default 580-row demonstration dataset exists
    init_db()
    with db_session() as conn:
        if get_active_dataset_id(conn) is None:
            saved = seed_synthetic_dataset(conn)
            logger.info("Seeded default synthetic dataset id=%s (%s rows)", saved["id"], saved["processed_count"])

    # Warm the semantic embedding model if available, without crashing server startup if offline
    try:
        embedding_service.load_model()
    except ModelUnavailableError as exc:
        logger.warning("Startup model warm-up skipped: %s", exc)
    yield


app = FastAPI(
    title="CivicSense AI API",
    description=(
        "Semantic Duplicate Incident Detection and Intelligent Complaint Clustering Platform. "
        "Powered by SentenceTransformers (all-MiniLM-L6-v2), Agglomerative Clustering, "
        "geo-aware disambiguation, and transparent multi-factor priority scoring."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_credentials=CORS_ALLOW_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

app.include_router(health.router)
app.include_router(datasets.router)
app.include_router(complaints.router)
app.include_router(semantic.router)
app.include_router(clusters.router)
app.include_router(priority.router)
app.include_router(dashboard.router)
app.include_router(geo.router)
app.include_router(evaluation.router)
app.include_router(exports.router)


@app.get("/")
def root():
    return {
        "name": "CivicSense AI",
        "tagline": "Every Complaint Matters. Every Pattern Reveals. Every Insight Drives Action.",
        "docs": "/docs",
        "health": "/api/health",
    }
