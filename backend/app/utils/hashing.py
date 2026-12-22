import hashlib


def compute_content_hash(title: str, description: str) -> str:
    """Compute SHA-256 hash for complaint text used to key cached embeddings."""
    payload = f"{(title or '').strip().lower()}||{(description or '').strip().lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
