import json

from fastapi import APIRouter, HTTPException

from app.database.db import db_session, get_active_dataset_id
from app.models.schemas import EvaluationRunRequest
from app.services.evaluation_service import run_evaluation

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


def _serialize_eval(row) -> dict:
    d = dict(row)
    d["details"] = json.loads(d.pop("details_json", "{}") or "{}")
    return d


@router.post("/run")
def execute_evaluation(payload: EvaluationRunRequest):
    with db_session() as conn:
        run_id = payload.run_id
        if run_id is None:
            ds_id = get_active_dataset_id(conn)
            if ds_id is None:
                raise HTTPException(status_code=400, detail="No active dataset found.")
            run = conn.execute(
                "SELECT id FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
                (ds_id,),
            ).fetchone()
            if not run:
                raise HTTPException(
                    status_code=400,
                    detail="No clustering run exists yet. Run clustering before evaluating.",
                )
            run_id = int(run["id"])
        try:
            saved = run_evaluation(conn, run_id=run_id, eval_mode=payload.eval_mode)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    return saved


@router.get("/latest")
def get_latest_evaluation():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"has_evaluation": False, "evaluation": None}
        row = conn.execute(
            """
            SELECT e.* FROM evaluation_runs e
            JOIN clustering_runs r ON r.id = e.run_id
            WHERE r.dataset_id = ?
            ORDER BY e.id DESC
            LIMIT 1
            """,
            (ds_id,),
        ).fetchone()
    if not row:
        return {"has_evaluation": False, "evaluation": None}
    return {"has_evaluation": True, "evaluation": _serialize_eval(row)}


@router.get("/history")
def get_evaluation_history():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"items": []}
        rows = conn.execute(
            """
            SELECT e.* FROM evaluation_runs e
            JOIN clustering_runs r ON r.id = e.run_id
            WHERE r.dataset_id = ?
            ORDER BY e.id DESC
            LIMIT 20
            """,
            (ds_id,),
        ).fetchall()
    return {"items": [_serialize_eval(r) for r in rows]}
