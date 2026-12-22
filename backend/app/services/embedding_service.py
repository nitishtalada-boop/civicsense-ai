"""
Real semantic embedding service backed by SentenceTransformers ('all-MiniLM-L6-v2').

Strict honesty policy:
  - Never returns random or fabricated similarity scores.
  - If the model package or weights cannot be loaded, raises ModelUnavailableError
    with clear setup instructions so the API returns HTTP 503 and the UI displays
    an informative banner.
  - Caches L2-normalized float32 embeddings inside SQLite keyed by SHA-256 content_hash
    so restarting or dragging the threshold slider never redundantly re-encodes rows.
"""

from __future__ import annotations

import logging
import threading
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.config import EMBEDDING_MODEL_NAME
from app.services.preprocessing import build_embedding_input

logger = logging.getLogger(__name__)


class ModelUnavailableError(RuntimeError):
    """Raised when SentenceTransformers or the pretrained model cannot be loaded."""


class EmbeddingService:
    def __init__(self, model_name: str = EMBEDDING_MODEL_NAME):
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()
        self._load_error: Optional[str] = None
        self._status: str = "not_loaded"  # not_loaded | loading | ready | unavailable
        self.embedding_dim: int = 384

    def get_status(self) -> Dict:
        return {
            "model_name": self.model_name,
            "status": self._status,
            "ready": self._status == "ready",
            "embedding_dim": self.embedding_dim,
            "error": self._load_error,
            "setup_hint": (
                None
                if self._status == "ready"
                else (
                    "Install 'sentence-transformers' in the backend Python environment "
                    f"and ensure internet access once to download '{self.model_name}' "
                    "(or point CIVICSENSE_EMBEDDING_MODEL to a local model directory)."
                )
            ),
        }

    def load_model(self) -> None:
        if self._status == "ready" and self._model is not None:
            return
        with self._lock:
            if self._status == "ready" and self._model is not None:
                return
            self._status = "loading"
            self._load_error = None
            try:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading semantic embedding model: %s", self.model_name)
                self._model = SentenceTransformer(self.model_name)
                test_vec = self._model.encode(
                    ["civic infrastructure check"], normalize_embeddings=True
                )
                self.embedding_dim = int(test_vec.shape[-1])
                self._status = "ready"
                logger.info("Model %s ready (dim=%d)", self.model_name, self.embedding_dim)
            except Exception as exc:
                self._model = None
                self._status = "unavailable"
                self._load_error = f"{type(exc).__name__}: {exc}"
                logger.warning("Failed to load model %s: %s", self.model_name, self._load_error)
                raise ModelUnavailableError(
                    f"Semantic model '{self.model_name}' could not be loaded ({self._load_error}). "
                    "CivicSense AI refuses to substitute random or simulated similarity scores."
                ) from exc

    def encode_texts(self, texts: List[str], batch_size: int = 64) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.embedding_dim), dtype=np.float32)
        self.load_model()
        assert self._model is not None
        vecs = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        arr = np.asarray(vecs, dtype=np.float32)
        # Ensure strict L2 normalization
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return arr / norms

    def encode_complaints(
        self, titles: List[str], descriptions: List[str], batch_size: int = 64
    ) -> np.ndarray:
        inputs = [build_embedding_input(t, d) for t, d in zip(titles, descriptions)]
        return self.encode_texts(inputs, batch_size=batch_size)


def vector_to_blob(vec: np.ndarray) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def blob_to_vector(blob: bytes, expected_dim: int = 384) -> Optional[np.ndarray]:
    if not blob:
        return None
    arr = np.frombuffer(blob, dtype=np.float32)
    if arr.size == 0 or (expected_dim and arr.size != expected_dim):
        return None
    return arr.copy()


def ensure_dataset_embeddings(conn, dataset_id: int, embedder: EmbeddingService) -> Tuple[int, int]:
    """
    Ensure every complaint in the dataset has a cached float32 embedding BLOB.
    Reuses existing blobs matching the same SHA-256 content_hash.
    Returns (newly_encoded_count, total_count).
    """
    rows = conn.execute(
        """
        SELECT complaint_id, title, description, content_hash, embedding_blob
        FROM complaints
        WHERE dataset_id = ?
        ORDER BY complaint_id
        """,
        (dataset_id,),
    ).fetchall()
    if not rows:
        return 0, 0

    # Reuse blobs from same content_hash across dataset if already encoded
    hash_cache: Dict[str, bytes] = {}
    for r in rows:
        if r["embedding_blob"]:
            hash_cache[r["content_hash"]] = r["embedding_blob"]

    missing_rows = []
    reused_updates = []
    for r in rows:
        if r["embedding_blob"]:
            continue
        cached = hash_cache.get(r["content_hash"])
        if cached:
            reused_updates.append((cached, r["complaint_id"]))
        else:
            missing_rows.append(r)

    if reused_updates:
        conn.executemany(
            "UPDATE complaints SET embedding_blob = ? WHERE complaint_id = ?",
            reused_updates,
        )

    newly_encoded = 0
    if missing_rows:
        # Deduplicate by content_hash before calling the transformer
        unique_by_hash: Dict[str, Tuple[str, str]] = {}
        for r in missing_rows:
            unique_by_hash[r["content_hash"]] = (r["title"], r["description"])
        hashes = list(unique_by_hash.keys())
        titles = [unique_by_hash[h][0] for h in hashes]
        descs = [unique_by_hash[h][1] for h in hashes]
        vectors = embedder.encode_complaints(titles, descs)
        new_hash_blobs = {h: vector_to_blob(vec) for h, vec in zip(hashes, vectors)}

        updates = [
            (new_hash_blobs[r["content_hash"]], r["complaint_id"])
            for r in missing_rows
        ]
        conn.executemany(
            "UPDATE complaints SET embedding_blob = ? WHERE complaint_id = ?",
            updates,
        )
        newly_encoded = len(missing_rows)

    return newly_encoded, len(rows)


# Shared singleton instance
embedding_service = EmbeddingService()
