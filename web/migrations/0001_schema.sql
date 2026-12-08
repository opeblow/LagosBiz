PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS analysis_runs (
  run_id TEXT PRIMARY KEY,
  snapshot_date TEXT NOT NULL,
  source TEXT NOT NULL,
  observations INTEGER NOT NULL,
  k INTEGER NOT NULL,
  analysis_crs TEXT NOT NULL,
  silhouette REAL,
  davies_bouldin REAL,
  calinski_harabasz REAL,
  inertia REAL,
  initialization_ari REAL,
  resampling_ari REAL,
  resampling_ari_std REAL,
  justification TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS business_locations (
  id INTEGER PRIMARY KEY,
  osm_id TEXT NOT NULL UNIQUE,
  business_name TEXT,
  category TEXT NOT NULL,
  source_tag TEXT,
  cluster_id INTEGER NOT NULL,
  dbscan_cluster_id INTEGER NOT NULL,
  longitude REAL NOT NULL,
  latitude REAL NOT NULL,
  easting_m REAL NOT NULL,
  northing_m REAL NOT NULL,
  snapshot_date TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_locations_category
  ON business_locations(category, id);
CREATE INDEX IF NOT EXISTS idx_locations_cluster
  ON business_locations(cluster_id, id);
CREATE INDEX IF NOT EXISTS idx_locations_category_cluster
  ON business_locations(category, cluster_id, id);

CREATE TABLE IF NOT EXISTS cluster_centroids (
  cluster_id INTEGER PRIMARY KEY,
  member_count INTEGER NOT NULL,
  longitude REAL NOT NULL,
  latitude REAL NOT NULL,
  easting_m REAL NOT NULL,
  northing_m REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS density_cells (
  cell_id INTEGER PRIMARY KEY,
  feature_count INTEGER NOT NULL,
  area_km2 REAL NOT NULL,
  per_km2 REAL NOT NULL,
  geometry_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_density_feature_count
  ON density_cells(feature_count DESC);

CREATE TABLE IF NOT EXISTS category_catalog (
  slug TEXT PRIMARY KEY,
  label TEXT NOT NULL,
  description TEXT NOT NULL,
  color TEXT NOT NULL
);

INSERT OR IGNORE INTO category_catalog (slug, label, description, color) VALUES
  ('bank', 'Banks & ATMs', 'Banks, branches and mapped cash points', '#d66a42'),
  ('restaurant', 'Food & drink', 'Restaurants, cafés and quick-service food', '#e9b11c'),
  ('supermarket', 'Markets & shops', 'Supermarkets and mapped convenience stores', '#218276'),
  ('pharmacy', 'Pharmacies', 'Mapped pharmacies and medicine shops', '#67835d'),
  ('hotel', 'Stays', 'Hotels, guest houses and motels', '#55708c'),
  ('other_commercial', 'Other commerce', 'Selected retail and personal services', '#98775a');
