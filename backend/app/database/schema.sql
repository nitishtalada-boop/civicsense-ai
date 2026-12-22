PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS datasets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'csv',
    is_synthetic INTEGER NOT NULL DEFAULT 0,
    record_count INTEGER NOT NULL DEFAULT 0,
    processed_count INTEGER NOT NULL DEFAULT 0,
    missing_summary_json TEXT NOT NULL DEFAULT '{}',
    validation_warnings_json TEXT NOT NULL DEFAULT '[]',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id TEXT PRIMARY KEY,
    dataset_id INTEGER NOT NULL,
    citizen_name TEXT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    cleaned_text TEXT NOT NULL,
    category TEXT NOT NULL,
    location TEXT NOT NULL,
    landmark TEXT,
    latitude REAL,
    longitude REAL,
    submitted_date TEXT NOT NULL,
    urgency TEXT NOT NULL,
    image_path TEXT,
    ground_truth_incident_id TEXT,
    is_synthetic INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'csv',
    embedding_blob BLOB,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_complaints_dataset ON complaints(dataset_id);
CREATE INDEX IF NOT EXISTS idx_complaints_category ON complaints(category);
CREATE INDEX IF NOT EXISTS idx_complaints_location ON complaints(location);
CREATE INDEX IF NOT EXISTS idx_complaints_date ON complaints(submitted_date);
CREATE INDEX IF NOT EXISTS idx_complaints_hash ON complaints(content_hash);

CREATE TABLE IF NOT EXISTS clustering_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    threshold REAL NOT NULL,
    geo_enabled INTEGER NOT NULL DEFAULT 1,
    geo_same_radius_m REAL NOT NULL DEFAULT 400.0,
    geo_max_radius_m REAL NOT NULL DEFAULT 1500.0,
    linkage TEXT NOT NULL DEFAULT 'average',
    total_complaints INTEGER NOT NULL DEFAULT 0,
    cluster_count INTEGER NOT NULL DEFAULT 0,
    multi_complaint_clusters INTEGER NOT NULL DEFAULT 0,
    singleton_count INTEGER NOT NULL DEFAULT 0,
    duplicate_pair_count INTEGER NOT NULL DEFAULT 0,
    avg_cluster_size REAL NOT NULL DEFAULT 0.0,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    model_name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_runs_dataset ON clustering_runs(dataset_id);

CREATE TABLE IF NOT EXISTS clusters (
    cluster_id TEXT PRIMARY KEY,
    run_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    representative_complaint_id TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    primary_category TEXT NOT NULL,
    primary_location TEXT NOT NULL,
    affected_locations_json TEXT NOT NULL DEFAULT '[]',
    center_lat REAL,
    center_lng REAL,
    complaint_count INTEGER NOT NULL DEFAULT 1,
    avg_similarity REAL NOT NULL DEFAULT 1.0,
    min_date TEXT,
    max_date TEXT,
    frequency_score REAL NOT NULL DEFAULT 0.0,
    urgency_score REAL NOT NULL DEFAULT 0.0,
    geo_impact_score REAL NOT NULL DEFAULT 0.0,
    priority_score REAL NOT NULL DEFAULT 0.0,
    priority_level TEXT NOT NULL DEFAULT 'Low',
    priority_reason TEXT NOT NULL DEFAULT '',
    explainability_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (run_id) REFERENCES clustering_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_clusters_run ON clusters(run_id);
CREATE INDEX IF NOT EXISTS idx_clusters_priority ON clusters(priority_score DESC);

CREATE TABLE IF NOT EXISTS cluster_members (
    run_id INTEGER NOT NULL,
    cluster_id TEXT NOT NULL,
    complaint_id TEXT NOT NULL,
    similarity_to_medoid REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (run_id, complaint_id),
    FOREIGN KEY (run_id) REFERENCES clustering_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (cluster_id) REFERENCES clusters(cluster_id) ON DELETE CASCADE,
    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_members_cluster ON cluster_members(cluster_id);

CREATE TABLE IF NOT EXISTS duplicate_pairs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    complaint_a_id TEXT NOT NULL,
    complaint_b_id TEXT NOT NULL,
    text_similarity REAL NOT NULL,
    distance_meters REAL,
    geo_adjusted_score REAL NOT NULL,
    location_status TEXT NOT NULL,
    same_cluster INTEGER NOT NULL DEFAULT 0,
    is_duplicate_candidate INTEGER NOT NULL DEFAULT 0,
    match_reason TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES clustering_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_pairs_run ON duplicate_pairs(run_id);
CREATE INDEX IF NOT EXISTS idx_pairs_score ON duplicate_pairs(geo_adjusted_score DESC);

CREATE TABLE IF NOT EXISTS priority_configs (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    frequency_weight REAL NOT NULL DEFAULT 0.40,
    urgency_weight REAL NOT NULL DEFAULT 0.35,
    geographic_impact_weight REAL NOT NULL DEFAULT 0.25,
    critical_min REAL NOT NULL DEFAULT 75.0,
    high_min REAL NOT NULL DEFAULT 55.0,
    medium_min REAL NOT NULL DEFAULT 35.0,
    geo_enabled INTEGER NOT NULL DEFAULT 1,
    geo_same_radius_m REAL NOT NULL DEFAULT 400.0,
    geo_max_radius_m REAL NOT NULL DEFAULT 1500.0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluation_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    eval_mode TEXT NOT NULL,
    dataset_size INTEGER NOT NULL,
    labeled_count INTEGER NOT NULL,
    total_pairs INTEGER NOT NULL,
    threshold REAL NOT NULL,
    precision REAL NOT NULL,
    recall REAL NOT NULL,
    f1_score REAL NOT NULL,
    cluster_purity REAL NOT NULL,
    tp INTEGER NOT NULL,
    fp INTEGER NOT NULL,
    fn INTEGER NOT NULL,
    tn INTEGER NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES clustering_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_eval_run ON evaluation_runs(run_id);
