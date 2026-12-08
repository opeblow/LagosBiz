import type { BusinessLocation, Cluster } from "./types";

export function explainAssignment(point: BusinessLocation, clusters: Cluster[]) {
  const distances = clusters
    .map((cluster) => ({
      id: cluster.cluster_id,
      km: Math.hypot(
        point.easting_m - cluster.easting_m,
        point.northing_m - cluster.northing_m,
      ) / 1000,
    }))
    .sort((a, b) => a.km - b.km);
  const assigned =
    distances.find((distance) => distance.id === point.cluster_id)?.km ??
    distances[0]?.km ??
    0;
  const next = distances.find((distance) => distance.id !== point.cluster_id)?.km ?? assigned;
  return { assigned, next };
}
