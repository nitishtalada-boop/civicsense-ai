# CivicSense AI — Evaluation Framework

## Ground-Truth Leakage Firewall

To ensure evaluation results are genuinely trustworthy:
- `ground_truth_incident_id` is **never** queried inside `execute_clustering_run()`, `preprocessing.py`, `embedding_service.py`, `similarity_service.py`, or `priority_service.py`.
- `backend/tests/test_no_leakage.py` programmatically verifies that removing or changing ground-truth labels yields **bit-for-bit identical** clustering outputs.

## Exact Metrics

Over all $N$ labeled complaints, CivicSense AI evaluates **all** $\binom{N}{2}$ unordered pairs $(i, j)$ with $i < j$ (no subsampling):

- **Ground-Truth Positive Pair:** `gt[i] == gt[j]`
- **Predicted Positive Pair:**
  - *Cluster Co-Membership Mode:* `cluster[i] == cluster[j]`
  - *Pairwise Threshold Mode:* `geo_adjusted_score[i, j] >= threshold`
- **Confusion Matrix:** Exact counts of `TP`, `FP`, `FN`, and `TN`.
- **Precision:** $\frac{\text{TP}}{\text{TP} + \text{FP}}$
- **Recall:** $\frac{\text{TP}}{\text{TP} + \text{FN}}$
- **F1-Score:** $\frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$
- **Cluster Purity:** $\frac{1}{N}\sum_{k} \max_{j} |C_k \cap G_j|$

## Synthetic Dataset Design (580 Records)

Generated deterministically by `backend/app/services/synthetic_generator.py` (`seed=20261222`) using clearly labeled Bengaluru demonstration coordinates:
- **35 multi-report incidents** across 6 civic categories with diverse paraphrases, informal phrasing, and occasional realistic spelling errors.
- **6 deliberate geo-separated hard-negative twin pairs** (12 distinct ground-truth incidents) with identical descriptions placed >5 km apart to prove geographic disambiguation prevents false merges.
- **44 standalone unrelated singleton complaints** testing false-merge resistance.
- **13 records with missing GPS coordinates** verifying graceful null handling without coordinate fabrication.

## Known Limitations

1. Synthetic demonstration data is used until an external municipal dataset with real ground-truth labels is uploaded.
2. `all-MiniLM-L6-v2` is English-focused; heavy regional slang or non-English complaints may reduce semantic recall.
3. Missing GPS coordinates fall back to coarser ward-name comparisons.
4. Average-linkage clustering depends on the chosen similarity threshold; use the Model Evaluation history chart to compare precision/recall trade-offs across thresholds (`0.60`, `0.75`, `0.90`).
