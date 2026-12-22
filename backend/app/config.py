import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path(os.getenv("CIVICSENSE_DB_PATH", str(DATA_DIR / "civicsense.db")))
SYNTHETIC_CSV_PATH = DATA_DIR / "synthetic_complaints_580.csv"
EMBEDDING_MODEL_NAME = os.getenv("CIVICSENSE_EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Default clustering & geo parameters
DEFAULT_SIMILARITY_THRESHOLD = 0.75
DEFAULT_GEO_ENABLED = True
DEFAULT_GEO_SAME_RADIUS_M = 400.0
DEFAULT_GEO_MAX_RADIUS_M = 1500.0
DEFAULT_GEO_DECAY_FLOOR = 0.65
DUPLICATE_PAIR_DISPLAY_FLOOR = 0.50
MAX_STORED_DUPLICATE_PAIRS = 5000

# Default priority weights (must sum to 1.0)
DEFAULT_PRIORITY_WEIGHTS = {
    "frequency": 0.40,
    "urgency": 0.35,
    "geographic_impact": 0.25,
}
DEFAULT_PRIORITY_BANDS = {
    "critical_min": 75.0,
    "high_min": 55.0,
    "medium_min": 35.0,
}

# Allowed civic categories
CATEGORIES = [
    "Road damage",
    "Water leakage",
    "Garbage accumulation",
    "Streetlight failure",
    "Drainage problems",
    "Other civic issues",
]

URGENCY_LEVELS = ["Low", "Medium", "High", "Critical"]
URGENCY_SCORES = {
    "Low": 25.0,
    "Medium": 50.0,
    "High": 75.0,
    "Critical": 100.0,
}

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# Comma-separated production origins, e.g.:
# CIVICSENSE_CORS_ORIGINS=https://civicsense-ai.vercel.app,https://custom-domain.com
_extra_origins_raw = os.getenv("CIVICSENSE_CORS_ORIGINS", "")
_extra_origins = [
    origin.strip().rstrip("/")
    for origin in _extra_origins_raw.split(",")
    if origin.strip()
]

if "*" in _extra_origins:
    CORS_ORIGINS = ["*"]
    CORS_ALLOW_CREDENTIALS = False
else:
    # Preserve order while deduplicating
    CORS_ORIGINS = list(dict.fromkeys(DEFAULT_CORS_ORIGINS + _extra_origins))
    CORS_ALLOW_CREDENTIALS = True

# Optional regex for preview deployments, e.g. ^https://.*\.vercel\.app$
CORS_ORIGIN_REGEX = os.getenv("CIVICSENSE_CORS_ORIGIN_REGEX", "").strip() or None
