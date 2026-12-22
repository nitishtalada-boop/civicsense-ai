# CivicSense AI — AI & Scoring Methodology

## 1. Text Preprocessing

Raw citizen descriptions are always preserved verbatim for auditing and UI display. For embedding generation, `preprocessing.py` applies:
1. Lowercase conversion and slash/hyphen normalization.
2. Punctuation cleanup retaining meaningful alphanumeric tokens.
3. Compression of elongated repeated characters (e.g., `waterrrr` → `water`).
4. Lightweight civic-domain typo & abbreviation normalization (e.g., `pothle` → `pothole`, `garbge` → `garbage`, `leekage` → `leakage`, `rd` → `road`, `opp` → `opposite`, `nr` → `near`).
5. Whitespace normalization.

## 2. Semantic Embeddings & Cosine Similarity

Each preprocessed complaint (`"{title}. {description}"`) is encoded using the pretrained transformer **`all-MiniLM-L6-v2`** into a 384-dimensional L2-normalized vector $\hat{e}_i$. Pairwise semantic similarity is computed as:

$$S_{\text{text}}(i, j) = \text{clip}(\hat{e}_i \cdot \hat{e}_j, \; 0, \; 1)$$

## 3. Geographic Disambiguation Gate

Pure text similarity can falsely merge identical civic complaints filed in completely different parts of a city. CivicSense AI computes the great-circle Haversine distance $d(i, j)$ in meters when both records provide GPS coordinates:

- **$d \le R_{\text{same}}$ (default 400 m):** Full semantic similarity preserved ($S_{\text{eff}} = S_{\text{text}}$).
- **$R_{\text{same}} < d \le R_{\text{max}}$ (default 400–1500 m):** Smooth linear decay down to $0.65 \times S_{\text{text}}$.
- **$d > R_{\text{max}}$ (default >1500 m):** Hard separation ($S_{\text{eff}} = 0$, $D_{\text{eff}} = 1.0$) so distinct physical incidents never merge.
- **Missing Coordinates:** Never fabricated. Falls back to normalized ward/locality comparison; conflicting named wards apply a conservative `0.55×` penalty and flag `different_ward_no_coords`.

## 4. Agglomerative Clustering

We construct the symmetric distance matrix $D = \text{clip}(1 - S_{\text{eff}}, 0, 1)$ and run scikit-learn's `AgglomerativeClustering(n_clusters=None, metric="precomputed", linkage="average", distance_threshold=1-threshold)`.

- Category is **not** used to force-merge unrelated descriptions.
- Representative cluster titles are selected from the **medoid** complaint (highest average intra-cluster similarity).
- Cluster summaries and explainability keywords use TF-IDF with domain stopword filtering.

## 5. Transparent Priority Scoring

All three mandatory factors are normalized to `0–100`:

$$\text{Priority Score} = w_F \cdot \text{Frequency} + w_U \cdot \text{Urgency} + w_G \cdot \text{GeoImpact}$$

- **Defaults:** $w_F = 0.40$, $w_U = 0.35$, $w_G = 0.25$ (configurable in UI; validated to sum to 1.00).
- **Frequency:** Log-smoothed scaling from `10` (singleton) to `100` (largest cluster in run).
- **Urgency:** Mean severity across member reports (`Low=25, Medium=50, High=75, Critical=100`).
- **Geographic Impact:** Weighted blend of spatial spread/footprint, distinct affected locations/wards, and volume share.
- **Bands:** Critical (≥75), High (55–74), Medium (35–54), Low (<35).

> Priority scores are decision-support recommendations, not automatic final administrative orders.
