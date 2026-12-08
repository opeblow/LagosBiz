export interface Snapshot {
  run_id: string;
  snapshot_date: string;
  source: string;
  observations: number;
  k: number;
  analysis_crs: string;
  silhouette: number | null;
  davies_bouldin: number | null;
  calinski_harabasz: number | null;
  inertia: number | null;
  initialization_ari: number | null;
  resampling_ari: number | null;
  resampling_ari_std: number | null;
  justification: string;
}

export interface Category {
  slug: string;
  label: string;
  description: string;
  color: string;
  feature_count: number;
}

export interface Cluster {
  cluster_id: number;
  member_count: number;
  longitude: number;
  latitude: number;
  easting_m: number;
  northing_m: number;
  categories?: string;
  leadingCategories: string[];
  share?: number;
}

export interface Summary {
  snapshot: Snapshot;
  categories: Category[];
  clusters: Cluster[];
}

export interface PatternResponse {
  snapshot: Snapshot;
  clusters: Cluster[];
  method: {
    name: string;
    k: number;
    inputs: string;
    validation: string;
  };
}

export interface BusinessLocation {
  id: number;
  osm_id: string;
  business_name: string | null;
  category: string;
  source_tag: string | null;
  cluster_id: number;
  dbscan_cluster_id: number;
  longitude: number;
  latitude: number;
  easting_m: number;
  northing_m: number;
}

export interface LocationPage {
  items: BusinessLocation[];
  nextCursor: number | null;
  snapshotDate: string | null;
}

export interface DensityFeature {
  type: "Feature";
  id: number;
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: number[][][] | number[][][][];
  };
  properties: { featureCount: number; areaKm2: number; perKm2: number };
}

export interface DensityCollection {
  type: "FeatureCollection";
  features: DensityFeature[];
}

export interface BoundaryFeature {
  type: "Feature";
  properties: Record<string, unknown>;
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: number[][][] | number[][][][];
  };
}

export interface BoundaryCollection {
  type: "FeatureCollection";
  features: BoundaryFeature[];
}
