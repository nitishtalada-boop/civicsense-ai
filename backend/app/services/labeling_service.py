"""
Representative cluster labeling, summarization, and explainable AI insights.
Uses medoid selection (highest mean intra-cluster semantic similarity) plus
TF-IDF keyword extraction—no invented facts or LLM hallucination.
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.services.similarity_service import extract_ward

EXTRA_STOPWORDS = [
    "please", "urgent", "urgently", "kindly", "immediately", "reported", "report",
    "complaint", "issue", "problem", "area", "near", "opposite", "since", "days",
    "day", "morning", "evening", "night", "week", "today", "yesterday", "affecting",
    "affected", "commuters", "residents", "people", "causing", "making", "needs",
    "need", "look", "resolve", "earliest", "attention", "repeated", "follow",
]


def select_medoid_index(sub_sim: np.ndarray) -> int:
    if sub_sim.shape[0] <= 1:
        return 0
    means = sub_sim.mean(axis=1)
    return int(np.argmax(means))


def extract_top_keywords(cleaned_texts: List[str], top_k: int = 5) -> List[str]:
    non_empty = [t for t in cleaned_texts if t and t.strip()]
    if not non_empty:
        return []
    try:
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

        stop = list(set(ENGLISH_STOP_WORDS) | set(EXTRA_STOPWORDS))
        vec = TfidfVectorizer(
            stop_words=stop,
            ngram_range=(1, 2),
            max_features=200,
            min_df=1,
            token_pattern=r"(?u)\b[a-zA-Z]{3,}\b",
        )
        mat = vec.fit_transform(non_empty)
        scores = np.asarray(mat.mean(axis=0)).ravel()
        terms = np.asarray(vec.get_feature_names_out())
        order = np.argsort(scores)[::-1]
        keywords = []
        for i in order:
            term = str(terms[i])
            if not any(term in k or k in term for k in keywords):
                keywords.append(term)
            if len(keywords) >= top_k:
                break
        return keywords
    except ValueError:
        return []


def build_cluster_label_and_explanation(
    member_rows: List[Dict],
    sub_text_sim: np.ndarray,
    sub_eff_sim: np.ndarray,
    threshold: float,
    geo_enabled: bool,
) -> Tuple[int, str, str, str, str, List[str], float, Dict]:
    """
    Returns:
      medoid_local_idx, title, summary, primary_category, primary_location,
      affected_locations, avg_similarity, explainability_dict
    """
    medoid_idx = select_medoid_index(sub_eff_sim)
    medoid = member_rows[medoid_idx]
    n = len(member_rows)

    cat_counts = Counter(r["category"] for r in member_rows)
    primary_category = cat_counts.most_common(1)[0][0]

    ward_counts = Counter(extract_ward(r["location"]) for r in member_rows)
    primary_ward = ward_counts.most_common(1)[0][0]

    loc_counts = Counter(r["location"] for r in member_rows)
    primary_location = loc_counts.most_common(1)[0][0]
    affected_locations = [loc for loc, _ in loc_counts.most_common(10)]

    # Average pairwise text similarity (upper triangle excluding diagonal)
    if n > 1:
        iu = np.triu_indices(n, k=1)
        avg_sim = float(np.mean(sub_text_sim[iu]))
        min_sim = float(np.min(sub_text_sim[iu]))
        max_sim = float(np.max(sub_text_sim[iu]))
    else:
        avg_sim = 1.0
        min_sim = 1.0
        max_sim = 1.0

    keywords = extract_top_keywords([r["cleaned_text"] for r in member_rows], top_k=5)
    title = medoid["title"].strip()
    if len(title) > 95:
        title = title[:92].rstrip() + "..."

    if n == 1:
        summary = (
            f"Standalone {primary_category.lower()} report in {primary_ward}. "
            f"No other complaint met the {threshold:.2f} similarity threshold"
            f"{' with geographic proximity check.' if geo_enabled else '.'}"
        )
        grouping_reason = (
            "Kept as a singleton incident because no neighboring complaint exceeded "
            f"the {threshold:.2f} semantic threshold"
            f"{' within the configured geographic radius.' if geo_enabled else '.'}"
        )
    else:
        kw_phrase = f" centered on {', '.join(keywords[:3])}" if keywords else ""
        summary = (
            f"{n} semantically related {primary_category.lower()} complaints{kw_phrase} "
            f"around {primary_location} (avg. text similarity {avg_sim*100:.1f}%)."
        )
        grouping_reason = (
            f"Grouped {n} citizen reports using all-MiniLM-L6-v2 embeddings and Agglomerative Clustering "
            f"(threshold {threshold:.2f}, {'geo-gating active' if geo_enabled else 'text-only mode'}). "
            f"Average pairwise semantic similarity is {avg_sim*100:.1f}% (range {min_sim*100:.1f}%–{max_sim*100:.1f}%)."
        )

    # Top example pair inside cluster for Explainable AI card
    top_pair_info = None
    if n > 1:
        iu = np.triu_indices(n, k=1)
        best_pos = int(np.argmax(sub_text_sim[iu]))
        pa, pb = int(iu[0][best_pos]), int(iu[1][best_pos])
        top_pair_info = {
            "complaint_a_id": member_rows[pa]["complaint_id"],
            "complaint_a_title": member_rows[pa]["title"],
            "complaint_b_id": member_rows[pb]["complaint_id"],
            "complaint_b_title": member_rows[pb]["title"],
            "text_similarity": round(float(sub_text_sim[pa, pb]), 4),
        }

    explainability = {
        "grouping_reason": grouping_reason,
        "top_keywords": keywords,
        "category_distribution": dict(cat_counts),
        "ward_distribution": dict(ward_counts),
        "similarity_stats": {
            "avg": round(avg_sim, 4),
            "min": round(min_sim, 4),
            "max": round(max_sim, 4),
        },
        "representative_complaint_id": medoid["complaint_id"],
        "representative_title": medoid["title"],
        "strongest_pair": top_pair_info,
    }

    return (
        medoid_idx,
        title,
        summary,
        primary_category,
        primary_location,
        affected_locations,
        round(avg_sim, 4),
        explainability,
    )
