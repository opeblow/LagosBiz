export interface Env {
  DB: D1Database;
}

interface RunRow {
  run_id: string;
  snapshot_date: string;
  source: string;
  observations: number;
  k: number;
  analysis_crs: string;
  silhouette: number | null;
  davies_bouldin: number | null;
  calinski_harabasz: number | null;
  initialization_ari: number | null;
  resampling_ari: number | null;
  resampling_ari_std: number | null;
  justification: string;
}

interface CategoryRow {
  slug: string;
  label: string;
  description: string;
  color: string;
  feature_count: number;
}

interface ClusterRow {
  cluster_id: number;
  member_count: number;
  longitude: number;
  latitude: number;
  easting_m: number;
  northing_m: number;
  categories: string;
}

interface LocationRow {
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
  snapshot_date: string;
}

interface DensityRow {
  cell_id: number;
  feature_count: number;
  area_km2: number;
  per_km2: number;
  geometry_json: string;
}

const CACHE_SECONDS = 900;
const MAX_LOCATION_PAGE = 1000;
const MAX_DENSITY_CELLS = 1000;
const CATEGORIES = new Set([
  "bank",
  "restaurant",
  "supermarket",
  "pharmacy",
  "hotel",
  "other_commercial",
]);

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/api/")) {
      return new Response("Not found", { status: 404 });
    }
    if (request.method !== "GET") {
      return json({ error: "This API is read-only." }, 405, { Allow: "GET" });
    }

    const route = url.pathname;
    if (![
      "/api/health",
      "/api/summary",
      "/api/patterns",
      "/api/locations",
      "/api/density",
    ].includes(route)) {
      return json({ error: "API route not found." }, 404);
    }

    const useCache = route !== "/api/health";
    const cache = caches.default;
    const cacheUrl = new URL(url);
    cacheUrl.searchParams.set("_cache", "v3");
    const cacheKey = new Request(cacheUrl.toString(), { method: "GET" });
    const cached = useCache ? await cache.match(cacheKey) : undefined;
    if (cached) return cached;

    try {
      let response: Response;
      if (route === "/api/health") {
        response = await getHealth(env.DB);
      } else if (route === "/api/summary") {
        response = await getSummary(env.DB);
      } else if (route === "/api/patterns") {
        response = await getPatterns(env.DB);
      } else if (route === "/api/locations") {
        response = await getLocations(url, env.DB);
      } else {
        response = await getDensity(url, env.DB);
      }

      const headers = new Headers(response.headers);
      headers.set(
        "Cache-Control",
        useCache
          ? `public, max-age=0, s-maxage=${CACHE_SECONDS}, stale-while-revalidate=86400`
          : "no-store",
      );
      headers.set("X-Content-Type-Options", "nosniff");
      const cacheable = new Response(response.body, {
        status: response.status,
        headers,
      });
      if (response.ok && useCache) ctx.waitUntil(cache.put(cacheKey, cacheable.clone()));
      return cacheable;
    } catch (error) {
      console.error("Atlas API request failed", error);
      return json({ error: "The analysis data is temporarily unavailable." }, 503, {
        "Cache-Control": "no-store",
      });
    }
  },
} satisfies ExportedHandler<Env>;

async function getSummary(db: D1Database): Promise<Response> {
  const session = db.withSession("first-unconstrained");
  const [run, categories, clusters] = await Promise.all([
    session
      .prepare("SELECT * FROM analysis_runs ORDER BY snapshot_date DESC LIMIT 1")
      .first<RunRow>(),
    session
      .prepare(
        `SELECT c.slug, c.label, c.description, c.color, COUNT(l.id) AS feature_count
         FROM category_catalog c
         LEFT JOIN business_locations l ON l.category = c.slug
         GROUP BY c.slug
         ORDER BY feature_count DESC, c.slug`,
      )
      .all<CategoryRow>(),
    session
      .prepare(
        `SELECT c.cluster_id, c.member_count, c.longitude, c.latitude, c.easting_m, c.northing_m,
                COALESCE((
                  SELECT GROUP_CONCAT(category, ', ')
                  FROM (
                    SELECT category FROM business_locations
                    WHERE cluster_id = c.cluster_id
                    GROUP BY category ORDER BY COUNT(*) DESC, category LIMIT 3
                  )
                ), '') AS categories
         FROM cluster_centroids c ORDER BY c.cluster_id`,
      )
      .all<ClusterRow>(),
  ]);

  if (!run) return json({ error: "No analysis snapshot has been loaded." }, 503);
  return json({
    snapshot: run,
    categories: categories.results,
    clusters: clusters.results.map((cluster) => ({
      ...cluster,
      leadingCategories: cluster.categories.split(", ").filter(Boolean).slice(0, 3),
    })),
  });
}

async function getHealth(db: D1Database): Promise<Response> {
  const snapshot = await db
    .withSession("first-unconstrained")
    .prepare("SELECT snapshot_date, observations FROM analysis_runs ORDER BY snapshot_date DESC LIMIT 1")
    .first<{ snapshot_date: string; observations: number }>();
  if (!snapshot) return json({ ok: false, database: "connected", snapshot: "missing" }, 503);
  return json({
    ok: true,
    service: "lagosbiz-atlas-api",
    database: "connected",
    snapshotDate: snapshot.snapshot_date,
    observations: snapshot.observations,
  });
}

async function getPatterns(db: D1Database): Promise<Response> {
  const session = db.withSession("first-unconstrained");
  const [run, clusters] = await Promise.all([
    session
      .prepare("SELECT * FROM analysis_runs ORDER BY snapshot_date DESC LIMIT 1")
      .first<RunRow>(),
    session
      .prepare(
        `SELECT c.cluster_id, c.member_count, c.longitude, c.latitude, c.easting_m, c.northing_m,
                COALESCE((
                  SELECT GROUP_CONCAT(category, ', ')
                  FROM (
                    SELECT category FROM business_locations
                    WHERE cluster_id = c.cluster_id
                    GROUP BY category ORDER BY COUNT(*) DESC, category LIMIT 3
                  )
                ), '') AS categories
         FROM cluster_centroids c ORDER BY c.cluster_id`,
      )
      .all<ClusterRow>(),
  ]);
  if (!run) return json({ error: "No analysis snapshot has been loaded." }, 503);
  return json({
    snapshot: run,
    clusters: clusters.results.map((cluster) => ({
      ...cluster,
      share: run.observations ? cluster.member_count / run.observations : 0,
      leadingCategories: cluster.categories.split(", ").filter(Boolean).slice(0, 3),
    })),
    method: {
      name: "K-Means",
      k: run.k,
      inputs: "Projected point coordinates in metres (EPSG:32631)",
      validation:
        "Internal geometry scores and seeded stability checks; no independent ground truth.",
    },
  });
}

async function getLocations(url: URL, db: D1Database): Promise<Response> {
  const category = url.searchParams.get("category");
  const clusterValue = url.searchParams.get("cluster");
  const cursorValue = url.searchParams.get("cursor");
  const requestedLimit = Number(url.searchParams.get("limit") ?? 500);
  const limit = Number.isInteger(requestedLimit)
    ? Math.max(1, Math.min(requestedLimit, MAX_LOCATION_PAGE))
    : 500;
  if (category && !CATEGORIES.has(category)) {
    return json({ error: "Unknown category filter." }, 400, { "Cache-Control": "no-store" });
  }
  const cluster = clusterValue === null ? null : Number(clusterValue);
  const cursor = cursorValue === null ? 0 : Number(cursorValue);
  if (cluster !== null && (!Number.isInteger(cluster) || cluster < 0 || cluster > 20)) {
    return json({ error: "Cluster must be an integer from 0 through 20." }, 400);
  }
  if (!Number.isSafeInteger(cursor) || cursor < 0) {
    return json({ error: "Cursor must be a non-negative integer." }, 400);
  }

  const filters = ["id > ?"];
  const values: (string | number)[] = [cursor];
  if (category) {
    filters.push("category = ?");
    values.push(category);
  }
  if (cluster !== null) {
    filters.push("cluster_id = ?");
    values.push(cluster);
  }
  values.push(limit + 1);
  const result = await db
    .withSession("first-unconstrained")
    .prepare(
      `SELECT id, osm_id, business_name, category, source_tag, cluster_id,
              dbscan_cluster_id, longitude, latitude, easting_m, northing_m, snapshot_date
       FROM business_locations WHERE ${filters.join(" AND ")} ORDER BY id LIMIT ?`,
    )
    .bind(...values)
    .all<LocationRow>();
  const items = result.results.slice(0, limit);
  const hasMore = result.results.length > limit;
  return json({
    items,
    nextCursor: hasMore ? items.at(-1)?.id ?? null : null,
    snapshotDate: items[0]?.snapshot_date ?? null,
  });
}

async function getDensity(url: URL, db: D1Database): Promise<Response> {
  const requestedLimit = Number(url.searchParams.get("limit") ?? 800);
  const limit = Number.isInteger(requestedLimit)
    ? Math.max(1, Math.min(requestedLimit, MAX_DENSITY_CELLS))
    : 800;
  const rows = await db
    .withSession("first-unconstrained")
    .prepare(
      `SELECT cell_id, feature_count, area_km2, per_km2, geometry_json
       FROM density_cells ORDER BY feature_count DESC, cell_id LIMIT ?`,
    )
    .bind(limit)
    .all<DensityRow>();
  return json({
    type: "FeatureCollection",
    features: rows.results.map((cell) => ({
      type: "Feature",
      id: cell.cell_id,
      geometry: JSON.parse(cell.geometry_json) as { type: string; coordinates: unknown },
      properties: {
        featureCount: cell.feature_count,
        areaKm2: cell.area_km2,
        perKm2: cell.per_km2,
      },
    })),
  });
}

function json(data: unknown, status = 200, extraHeaders: HeadersInit = {}): Response {
  const headers = new Headers(extraHeaders);
  headers.set("Content-Type", "application/json; charset=utf-8");
  headers.set("X-Content-Type-Options", "nosniff");
  return new Response(JSON.stringify(data), { status, headers });
}
