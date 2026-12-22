from fastapi import APIRouter, HTTPException

from app.database.db import db_session, get_active_dataset_id
from app.services.embedding_service import ModelUnavailableError, embedding_service

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        comp_count = 0
        run_count = 0
        embedded_count = 0
        if ds_id is not None:
            comp_count = conn.execute(
                "SELECT COUNT(*) AS c FROM complaints WHERE dataset_id = ?", (ds_id,)
            ).fetchone()["c"]
            embedded_count = conn.execute(
                "SELECT COUNT(*) AS c FROM complaints WHERE dataset_id = ? AND embedding_blob IS NOT NULL",
                (ds_id,),
            ).fetchone()["c"]
            run_count = conn.execute(
                "SELECT COUNT(*) AS c FROM clustering_runs WHERE dataset_id = ?", (ds_id,)
            ).fetchone()["c"]
    return {
        "status": "ok",
        "service": "CivicSense AI Backend",
        "active_dataset_id": ds_id,
        "complaints_count": int(comp_count),
        "embedded_count": int(embedded_count),
        "clustering_runs_count": int(run_count),
        "model": embedding_service.get_status(),
    }


@router.get("/model/status")
def model_status():
    return embedding_service.get_status()


@router.post("/model/warm")
def warm_model():
    try:
        embedding_service.load_model()
        return embedding_service.get_status()
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "MODEL_UNAVAILABLE",
                "message": str(exc),
                "setup_hint": embedding_service.get_status()["setup_hint"],
            },
        )
