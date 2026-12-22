# CivicSense AI — System Architecture

## Overview

CivicSense AI follows a modular three-tier architecture designed for transparency, fast interactive threshold experimentation, and zero-leakage evaluation:

1. **Presentation Layer (`frontend/`)** — React 18 + Vite SPA with Tailwind CSS, Lucide React icons, Recharts visualizations, and Leaflet/OpenStreetMap maps. Separates the calm **Public / Citizen Portal** (`/`, `/report`) from the **Admin Intelligence Console** (`/admin/*`).
2. **Application & AI Layer (`backend/`)** — FastAPI REST API orchestrating modular services:
   - `preprocessing.py` — Lowercasing, punctuation cleanup, repeated-letter compression, and civic typo/abbreviation normalization.
   - `embedding_service.py` — Singleton `SentenceTransformer("all-MiniLM-L6-v2")` encoder producing L2-normalized 384-d float32 vectors, cached in SQLite keyed by SHA-256 `content_hash`.
   - `similarity_service.py` — Vectorized cosine similarity matrix combined with Haversine geographic gating.
   - `clustering_service.py` — `AgglomerativeClustering(metric="precomputed", linkage="average")` plus run-to-run diff calculation.
   - `labeling_service.py` — Medoid representative selection, TF-IDF top keywords, and explainability rationale builder.
   - `priority_service.py` — Configurable normalized 0–100 priority scorer (`0.40F + 0.35U + 0.25G`).
   - `evaluation_service.py` — Strictly isolated ground-truth evaluation over all unordered pairs.
   - `dataset_service.py` — CSV validation, missing-value auditing, synthetic seeding, and export.
3. **Persistence Layer (`backend/data/civicsense.db`)** — SQLite database storing `datasets`, `complaints` (including cached float32 `embedding_blob`), `clustering_runs`, `clusters`, `cluster_members`, `duplicate_pairs`, `priority_configs`, and `evaluation_runs`. Uses `PRAGMA journal_mode = DELETE` to remain reliable on cloud-synced folders such as OneDrive.

## Performance Characteristics

- **One-Time Embedding Cost:** Each unique `(title, description)` content hash is encoded once and stored in SQLite. Re-clustering skips transformer inference entirely.
- **Interactive Threshold Re-clustering:** For 580 complaints, vectorized cosine similarity + Haversine distance + Agglomerative Clustering finishes in milliseconds on CPU, enabling smooth live threshold adjustments.
- **Honest Failure Boundary:** Missing model weights return HTTP `503 MODEL_UNAVAILABLE` with explicit setup hints—never random fallback scores.
