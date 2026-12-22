"""
CSV dataset import, validation, missing-value handling, synthetic seeding, and export.
"""

from __future__ import annotations

import io
import json
import math
from datetime import date
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

from app.config import CATEGORIES, SYNTHETIC_CSV_PATH, URGENCY_LEVELS
from app.database.db import utc_now_iso
from app.services.preprocessing import preprocess_text
from app.services.synthetic_generator import write_synthetic_csv
from app.utils.hashing import compute_content_hash

REQUIRED_COLUMNS = [
    "complaint_title",
    "complaint_description",
    "category",
    "location",
]

OPTIONAL_COLUMNS = [
    "complaint_id",
    "latitude",
    "longitude",
    "submitted_date",
    "urgency",
    "ground_truth_incident_id",
]


def _safe_float(val) -> float | None:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    s = str(val).strip()
    if not s or s.lower() in {"nan", "null", "none", "n/a"}:
        return None
    try:
        f = float(s)
        return f if math.isfinite(f) else None
    except ValueError:
        return None


def _normalize_category(val: str) -> str:
    s = (val or "").strip()
    for c in CATEGORIES:
        if c.lower() == s.lower():
            return c
    sl = s.lower()
    if "road" in sl or "pothole" in sl:
        return "Road damage"
    if "water" in sl or "pipe" in sl or "leak" in sl:
        return "Water leakage"
    if "garbag" in sl or "trash" in sl or "waste" in sl:
        return "Garbage accumulation"
    if "light" in sl or "lamp" in sl:
        return "Streetlight failure"
    if "drain" in sl or "sewag" in sl or "flood" in sl or "manhole" in sl:
        return "Drainage problems"
    return "Other civic issues"


def _normalize_urgency(val: str) -> str:
    s = (val or "").strip().capitalize()
    if s in URGENCY_LEVELS:
        return s
    return "Medium"


def _normalize_date(val) -> str:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return date.today().isoformat()
    s = str(val).strip()
    if not s:
        return date.today().isoformat()
    try:
        parsed = pd.to_datetime(s, errors="coerce")
        if pd.isna(parsed):
            return date.today().isoformat()
        return parsed.strftime("%Y-%m-%d")
    except Exception:
        return date.today().isoformat()


def ingest_dataframe(
    conn,
    df: pd.DataFrame,
    dataset_name: str,
    source_type: str = "csv",
    is_synthetic: bool = False,
    replace_active: bool = True,
) -> Dict:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing_required = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_required:
        raise ValueError(
            f"Uploaded CSV is missing required column(s): {', '.join(missing_required)}"
        )

    total_rows = int(len(df))
    if total_rows == 0:
        raise ValueError("Uploaded CSV contains no rows.")

    missing_summary: Dict[str, int] = {}
    for col in REQUIRED_COLUMNS + OPTIONAL_COLUMNS:
        if col in df.columns:
            null_cnt = int(df[col].isna().sum() + (df[col].astype(str).str.strip() == "").sum())
            # Avoid double counting NaNs converted to "nan" string
            real_null = int(
                df[col].apply(lambda v: v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "").sum()
            )
            if real_null > 0:
                missing_summary[col] = real_null
        else:
            missing_summary[col] = total_rows

    warnings: List[str] = []
    if "latitude" in missing_summary or "longitude" in missing_summary:
        warnings.append(
            "Some records are missing GPS coordinates; CivicSense AI leaves them NULL (never fabricates coordinates) "
            "and uses ward/locality text matching for those pairs."
        )
    if "ground_truth_incident_id" not in df.columns:
        warnings.append(
            "No 'ground_truth_incident_id' column found. Clustering works normally, "
            "but supervised Model Evaluation requires labeled ground-truth IDs."
        )

    if replace_active:
        conn.execute("UPDATE datasets SET is_active = 0")

    cur = conn.execute(
        """
        INSERT INTO datasets (
            name, source_type, is_synthetic, record_count, processed_count,
            missing_summary_json, validation_warnings_json, is_active, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (
            dataset_name,
            source_type,
            1 if is_synthetic else 0,
            total_rows,
            0,
            json.dumps(missing_summary),
            json.dumps(warnings),
            utc_now_iso(),
        ),
    )
    dataset_id = int(cur.lastrowid)

    # Carry forward cached embeddings for identical content_hash from prior datasets
    existing_blobs = {
        r["content_hash"]: r["embedding_blob"]
        for r in conn.execute(
            "SELECT DISTINCT content_hash, embedding_blob FROM complaints WHERE embedding_blob IS NOT NULL"
        ).fetchall()
    }

    now = utc_now_iso()
    seen_ids = set()
    to_insert: List[Tuple] = []
    skipped = 0
    prefix = "CS-DEMO" if is_synthetic else f"CS-DS{dataset_id}"

    for idx, row in df.iterrows():
        title = "" if pd.isna(row.get("complaint_title")) else str(row.get("complaint_title")).strip()
        desc = "" if pd.isna(row.get("complaint_description")) else str(row.get("complaint_description")).strip()
        loc = "" if pd.isna(row.get("location")) else str(row.get("location")).strip()
        if not title and not desc:
            skipped += 1
            continue
        if not title:
            title = desc[:72]
        if not desc:
            desc = title
        if not loc:
            loc = "Unspecified"

        raw_id = "" if pd.isna(row.get("complaint_id")) else str(row.get("complaint_id")).strip()
        cid = raw_id if raw_id else f"{prefix}-{int(idx) + 1:04d}"
        # Ensure global uniqueness across datasets inside SQLite
        if cid in seen_ids or conn.execute("SELECT 1 FROM complaints WHERE complaint_id = ?", (cid,)).fetchone():
            cid = f"{prefix}-{dataset_id}-{int(idx) + 1:04d}"
        seen_ids.add(cid)

        lat = _safe_float(row.get("latitude"))
        lon = _safe_float(row.get("longitude"))
        if lat is not None and not (-90.0 <= lat <= 90.0):
            lat = None
        if lon is not None and not (-180.0 <= lon <= 180.0):
            lon = None

        gt_raw = row.get("ground_truth_incident_id")
        gt_id = None if (gt_raw is None or (isinstance(gt_raw, float) and math.isnan(gt_raw)) or str(gt_raw).strip() == "") else str(gt_raw).strip()

        cat = _normalize_category("" if pd.isna(row.get("category")) else str(row.get("category")))
        urg = _normalize_urgency("" if pd.isna(row.get("urgency")) else str(row.get("urgency")))
        sub_date = _normalize_date(row.get("submitted_date"))
        cleaned = preprocess_text(f"{title}. {desc}")
        chash = compute_content_hash(title, desc)
        blob = existing_blobs.get(chash)

        to_insert.append((
            cid, dataset_id, None, title, desc, cleaned, cat, loc, None,
            lat, lon, sub_date, urg, None, gt_id, 1 if is_synthetic else 0,
            "synthetic" if is_synthetic else "csv", blob, chash, now,
        ))

    conn.executemany(
        """
        INSERT INTO complaints (
            complaint_id, dataset_id, citizen_name, title, description, cleaned_text,
            category, location, landmark, latitude, longitude, submitted_date,
            urgency, image_path, ground_truth_incident_id, is_synthetic,
            source, embedding_blob, content_hash, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        to_insert,
    )

    if skipped > 0:
        warnings.append(f"Skipped {skipped} empty row(s) missing both title and description.")

    conn.execute(
        "UPDATE datasets SET processed_count = ?, validation_warnings_json = ? WHERE id = ?",
        (len(to_insert), json.dumps(warnings), dataset_id),
    )

    saved = dict(conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone())
    saved["missing_summary"] = missing_summary
    saved["validation_warnings"] = warnings
    saved["skipped_rows"] = skipped
    return saved


def seed_synthetic_dataset(conn, force_regenerate: bool = False) -> Dict:
    csv_path: Path = SYNTHETIC_CSV_PATH
    if force_regenerate or not csv_path.exists():
        write_synthetic_csv(csv_path)
    df = pd.read_csv(csv_path)
    return ingest_dataframe(
        conn=conn,
        df=df,
        dataset_name="Bengaluru Civic Demo Dataset (580 Synthetic Records)",
        source_type="synthetic_csv",
        is_synthetic=True,
        replace_active=True,
    )


def export_dataset_csv(conn, dataset_id: int) -> str:
    rows = conn.execute(
        """
        SELECT complaint_id, title AS complaint_title, description AS complaint_description,
               category, location, latitude, longitude, submitted_date, urgency,
               ground_truth_incident_id, is_synthetic, source
        FROM complaints
        WHERE dataset_id = ?
        ORDER BY complaint_id
        """,
        (dataset_id,),
    ).fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue()
