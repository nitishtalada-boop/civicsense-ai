---
title: CivicSense AI Backend
emoji: 🏙️
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# CivicSense AI — Backend API

FastAPI semantic duplicate incident detection and complaint clustering API powered by `all-MiniLM-L6-v2`, geo-aware Agglomerative Clustering, SQLite persistence, and isolated ground-truth evaluation.

## Endpoints
- Health: `/api/health`
- Interactive OpenAPI Docs: `/docs`
- Model Status: `/api/model/status`

## Environment Variables (Hugging Face Space → Settings → Variables)
- `CIVICSENSE_CORS_ORIGINS`: Your deployed Vercel frontend URL (e.g. `https://your-app.vercel.app`)
- `CIVICSENSE_CORS_ORIGIN_REGEX`: Optional regex for preview deploys (e.g. `^https://.*\.vercel\.app$`)
- `CIVICSENSE_EMBEDDING_MODEL`: Defaults to `all-MiniLM-L6-v2` (pre-cached in the Docker image)
