import re
from typing import Dict, List

# Lightweight civic-domain spelling and abbreviation normalization.
# Raw original text is ALWAYS preserved separately for UI display and auditing.
SPELLING_AND_ABBREV_MAP: Dict[str, str] = {
    "rd": "road",
    "st": "street",
    "opp": "opposite",
    "nr": "near",
    "jn": "junction",
    "blk": "block",
    "mkt": "market",
    "hosp": "hospital",
    "schl": "school",
    "stn": "station",
    "apt": "apartment",
    "apts": "apartments",
    "lmk": "landmark",
    "pothle": "pothole",
    "pothols": "potholes",
    "pothol": "pothole",
    "potehole": "pothole",
    "garbge": "garbage",
    "garabge": "garbage",
    "garbaje": "garbage",
    "rubish": "rubbish",
    "dumpng": "dumping",
    "leek": "leak",
    "leekage": "leakage",
    "leking": "leaking",
    "brkn": "broken",
    "brokn": "broken",
    "streeetlight": "streetlight",
    "streelight": "streetlight",
    "strtlight": "streetlight",
    "draiange": "drainage",
    "drinage": "drainage",
    "drainag": "drainage",
    "sewge": "sewage",
    "sewerge": "sewerage",
    "overflowng": "overflowing",
    "overflw": "overflow",
    "blkage": "blockage",
    "blockd": "blocked",
    "clogd": "clogged",
    "dmg": "damage",
    "damagedd": "damaged",
    "smel": "smell",
    "foulsmell": "foul smell",
    "mosqito": "mosquito",
    "mosquitos": "mosquitoes",
    "wtr": "water",
    "elctric": "electric",
    "lmp": "lamp",
    "lt": "light",
    "lts": "lights",
    "govt": "government",
    "manhol": "manhole",
    "fotpth": "footpath",
    "footpth": "footpath",
    "pavment": "pavement",
    "traffc": "traffic",
    "siganal": "signal",
    "sgnl": "signal",
    "plz": "please",
    "pls": "please",
    "immdt": "immediate",
    "urgnt": "urgent",
    "wrk": "work",
    "wrkng": "working",
    "nt": "not",
}

MULTI_SPACE_RE = re.compile(r"\s+")
PUNCT_CLEAN_RE = re.compile(r"[^\w\s'-]")
REPEAT_CHAR_RE = re.compile(r"([a-z])\1{2,}")


def preprocess_text(text: str) -> str:
    """
    Normalize complaint text for semantic embedding while preserving meaningful terms.
    Steps:
      1. Lowercase conversion
      2. Punctuation cleanup (keep alphanumerics, apostrophes, hyphens)
      3. Collapse repeated elongated letters (e.g., 'brokennn' -> 'brokenn' / 'sooon' -> 'soon')
      4. Token-level civic abbreviation & typo normalization
      5. Whitespace normalization
    """
    if not text:
        return ""
    cleaned = text.lower()
    cleaned = cleaned.replace("/", " ").replace("&", " and ").replace("-", " ")
    cleaned = PUNCT_CLEAN_RE.sub(" ", cleaned)
    cleaned = MULTI_SPACE_RE.sub(" ", cleaned).strip()

    tokens: List[str] = []
    for tok in cleaned.split():
        # Compress 3+ identical repeated chars (e.g. 'waterrrr' -> 'water')
        tok_norm = REPEAT_CHAR_RE.sub(r"\1", tok)
        mapped = SPELLING_AND_ABBREV_MAP.get(tok_norm)
        if mapped:
            tokens.append(mapped)
        else:
            tokens.append(SPELLING_AND_ABBREV_MAP.get(tok, tok_norm))

    return MULTI_SPACE_RE.sub(" ", " ".join(tokens)).strip()


def build_embedding_input(title: str, description: str) -> str:
    """Combine cleaned title and description into the canonical model input."""
    t = preprocess_text(title or "")
    d = preprocess_text(description or "")
    if t and d:
        return f"{t}. {d}"
    return t or d


def extract_shared_meaning_tokens(text_a: str, text_b: str, max_tokens: int = 8) -> List[str]:
    """Return informative shared normalized tokens to support human-readable explanations."""
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "near", "very", "have",
        "has", "had", "not", "are", "was", "were", "been", "being", "there", "here",
        "into", "onto", "over", "under", "since", "days", "day", "please", "urgent",
        "issue", "problem", "complaint", "area", "road", "street", "people", "causing",
    }
    toks_a = {w for w in preprocess_text(text_a).split() if len(w) > 2 and w not in stop}
    toks_b = {w for w in preprocess_text(text_b).split() if len(w) > 2 and w not in stop}
    shared = sorted(toks_a & toks_b)
    return shared[:max_tokens]
