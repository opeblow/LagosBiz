import { describe, expect, it } from "vitest";
import { explainAssignment } from "../src/model";
import type { BusinessLocation, Cluster } from "../src/types";

const point: BusinessLocation = {
  id: 8,
  osm_id: "node/8",
  business_name: "Mapped place",
  category: "bank",
  source_tag: "amenity=bank",
  cluster_id: 1,
  dbscan_cluster_id: -1,
  longitude: 3.4,
  latitude: 6.5,
  easting_m: 1000,
  northing_m: 2000,
};

const centers: Cluster[] = [
  { cluster_id: 0, member_count: 10, longitude: 3.3, latitude: 6.5, easting_m: 5000, northing_m: 2000, leadingCategories: [] },
  { cluster_id: 1, member_count: 20, longitude: 3.4, latitude: 6.5, easting_m: 1200, northing_m: 2000, leadingCategories: [] },
  { cluster_id: 2, member_count: 12, longitude: 3.5, latitude: 6.5, easting_m: 1000, northing_m: 9000, leadingCategories: [] },
];

describe("K-Means assignment explanation", () => {
  it("reports distances from the selected point to its assigned and next closest centers", () => {
    expect(explainAssignment(point, centers)).toEqual({ assigned: 0.2, next: 4 });
  });

  it("returns zero distances when the model has no centroids", () => {
    expect(explainAssignment(point, [])).toEqual({ assigned: 0, next: 0 });
  });
});
