# CivicSense AI

**Semantic Duplicate Incident Detection and Intelligent Complaint Clustering Platform**

> *"Every Complaint Matters. Every Pattern Reveals. Every Insight Drives Action."*

CivicSense AI is a full-stack civic intelligence platform that processes 500+ citizen complaints, detects semantically similar reports even when worded differently, prevents false merges across distant physical locations using GPS Haversine gating, groups related complaints into inspectable incident clusters, computes transparent multi-factor priority scores, and evaluates accuracy honestly against isolated ground-truth labels.

---

## Key Capabilities

- **Landing Page & Citizen Complaint Portal** — Distinct public experience with validated complaint submission, unique ID generation (`CS-YYYY-XXXX`), optional image upload, complaint-ID lookup tracker, and instant AI matching against existing clusters.
- **Admin Intelligence Console** — Smart-city SaaS dashboard featuring deep forest green (`#123B35`) & soft mint (`#EAF5F0`) styling, real-time KPIs, and 5 filter-reactive Recharts visualizations.
- **Real Semantic Duplicate Detection** — Uses `SentenceTransformer("all-MiniLM-L6-v2")` 384-d L2-normalized embeddings, civic-domain preprocessing, cosine similarity, and live A-vs-B comparison.
- **Geo-Aware Agglomerative Clustering** — Prevents identical wording in distant wards (>1.5 km) from merging into the same physical incident.
- **Functional Interactive Similarity Threshold** — Adjusting the slider (`0.45–0.95`, presets `0.60`, `0.75`, `0.90`) genuinely recomputes clusters, counts, charts, and displays before-vs-after deltas.
- **Transparent Priority Intelligence** — Normalized 0–100 formula: `0.40 × Frequency + 0.35 × Urgency + 0.25 × Geographic Impact` (configurable), complete with factor breakdown and decision-support disclaimer.
- **Geographic Intelligence** — Interactive Leaflet + OpenStreetMap map with priority-colored markers, hotspot rings, ward concentration rankings, and honest handling of missing coordinates.
- **Honest Model Evaluation** — Isolated ground-truth evaluation computing exact pairwise Precision, Recall, F1-score, 2×2 confusion matrix, and Cluster Purity across all `N(N-1)/2` unordered pairs.
- **Dataset Management** — Ships with a deterministic **580-record clearly labeled synthetic demonstration dataset** (`backend/data/synthetic_complaints_580.csv`), plus CSV upload, validation, missing-value reporting, preview, and CSV/printable-PDF export.

---

## Local Setup & Launch

### Prerequisites
- **Python 3.10+** (verified with Python 3.13.5)
- **Node.js 18+ & npm** (required for the React/Vite frontend)

### 1. Start the Backend (FastAPI + SQLite + MiniLM)

```powershell
cd civicsense-ai/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

- On first startup, FastAPI automatically:
  1. Initializes SQLite (`backend/data/civicsense.db`).
  2. Seeds the **580-record synthetic demonstration dataset** if the database is empty.
  3. Attempts to load `all-MiniLM-L6-v2` (cached locally by Hugging Face after the first download). If offline, the server stays online and honestly returns HTTP `503 MODEL_UNAVAILABLE` with setup instructions instead of faking scores.
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### 2. Start the Frontend (React + Vite + Tailwind)

```powershell
cd civicsense-ai/frontend
npm install
npm run dev
```

- Open `http://localhost:5173`
- Vite proxies `/api/*` and `/uploads/*` directly to `http://127.0.0.1:8000`.

### 3. Run Automated Verification Tests

```powershell
cd civicsense-ai/backend
pytest -v
```

Tests verify:
- Text preprocessing & typo/abbreviation normalization
- Geographic disambiguation (identical text in distant wards never merges)
- Interactive similarity threshold genuinely altering cluster membership
- Exact priority formula calculation & band classification
- Strict ground-truth isolation (no data leakage) & exact hand-computed metrics

---

## Project Structure

```text
civicsense-ai/
├── frontend/                  # React 18 + Vite + Tailwind + Recharts + Leaflet
├── backend/                   # FastAPI + SQLite + SentenceTransformers + Scikit-learn
│   ├── main.py
│   ├── requirements.txt
│   ├── app/
│   │   ├── routes/            # REST API endpoints
│   │   ├── services/          # Preprocessing, embeddings, similarity, clustering, priority, eval
│   │   ├── models/            # Pydantic v2 schemas
│   │   ├── database/          # SQLite schema & connection helper
│   │   └── utils/             # Haversine geo math & SHA-256 hashing
│   ├── data/                  # Synthetic 580-record CSV & uploads
│   └── tests/                 # Automated verification suite
└── documentation/
    ├── architecture.md
    ├── methodology.md
    └── evaluation.md
```

---

## Honesty & Ethics Note

- All seeded records are explicitly flagged `is_synthetic = true` and labeled as **Synthetic Demonstration Data**.
- CivicSense AI never invents GPS coordinates for real complaints lacking coordinates.
- CivicSense AI never fabricates similarity scores, accuracy metrics, or dashboard numbers.
- Priority scores are decision-support recommendations and do not replace human municipal authority.
