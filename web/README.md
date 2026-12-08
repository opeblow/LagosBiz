# LagosBiz Atlas web application

LagosBiz Atlas pairs the repository's spatial machine-learning research with a
public, read-only exploration product. The web app is a React + TypeScript SPA served
as static assets by one Cloudflare Worker. Its same-origin API reads the retained
OSM snapshot and model outputs from Cloudflare D1.

## What is in the app

- **Explore:** filter mapped places by category or K-Means group; switch between
  cluster, category, and 1 km density views; inspect a point and its OpenStreetMap
  feature record.
- **Patterns:** review cluster sizes, centroids, leading categories, internal model
  diagnostics, and the K=3 selection rationale.
- **Method:** see how the model uses projected coordinates, what the internal metrics
  mean, and where interpretation needs independent local evidence.
- **Explainable assignment:** selecting a point compares its projected distance to
  each stored centroid and shows the assigned and next-closest centre distances.

The AI/ML component is the real, precomputed K-Means analysis in this repository. It
is not a generative chatbot or a demand predictor. Cluster labels describe proximity
in the retained OSM snapshot, not business quality, neighborhood need, or ground
truth.

## Stack and architecture

```mermaid
flowchart LR
  B[Browser: React + TypeScript] -->|same-origin GET| W[Cloudflare Worker API]
  W --> C[Worker Cache API: 15 minute shared response cache]
  C --> D[D1: indexed snapshot tables]
  W --> A[Cloudflare static assets]
  D -->|read session| R[Optional D1 global read replicas]
  B --> G[Static OSM Lagos boundary]
```

The app uses Cloudflare's Vite plugin and Workers Static Assets. The Worker exposes
read-only JSON routes; unsupported methods receive `405`. Category and cluster
filters are validated, result counts are capped, and location results use a stable
keyset cursor. Public OSM feature IDs, optional names, category tags, coordinates,
clusters, evaluation metrics, and occupied density cells are indexed or retained in
D1. The worker uses D1 sessions so D1 global read replication can be enabled later.

All public pages are static assets and are served at Cloudflare's edge. Responses for
summary, pattern, location, and density endpoints use the Worker Cache API with a
15-minute shared cache lifetime and stale revalidation. Health checks are uncached.
The D1 query paths use indexes for category, cluster, and cell count. This is a
read-heavy design suited to a public atlas; it has no user accounts or write API.

This is a scaling design, not a load-test result or a promise of a specific request
rate. A single D1 database is single-threaded; enable D1 read replication in the
Cloudflare dashboard for higher global read throughput and run a workload test before
setting traffic or latency targets. Cloudflare documents D1's per-database limits and
[read replication with the Sessions API](https://developers.cloudflare.com/d1/best-practices/read-replication/).

## Local development

Requirements: Node.js 22 or newer and npm. From this directory:

```powershell
npm ci
npx wrangler d1 migrations apply lagosbiz-atlas --local
npm run dev
```

Open <http://localhost:5173>. Vite runs the frontend and Worker in Cloudflare's local
runtime. Local D1 data lives under `.wrangler/` and is not committed. The default
`wrangler.jsonc` contains a clearly marked placeholder `database_id`; it is suitable
for local development. The local seed migration contains the retained 748-feature
OSM snapshot and 200 occupied density cells, not synthetic demo data.

Useful checks:

```powershell
npm run typecheck
npm test
npm run build
```

To capture the four page screenshots and run browser smoke checks, start the dev
server and run:

```powershell
npm run screenshots
```

The screenshot script verifies the API snapshot, cluster/category totals, point
selection and centroid explanation, category filter, density layer, browser errors,
and 390 px mobile overflow. It writes screenshots under `docs/screenshots/`.

## API

All routes are same-origin. JSON responses include cache and content-safety headers.

| Route | Purpose |
|---|---|
| `GET /api/health` | Uncached D1 and snapshot health check |
| `GET /api/summary` | Snapshot metadata, category totals, and centroid summaries |
| `GET /api/patterns` | K-Means metrics, cluster shares, and leading categories |
| `GET /api/locations?category=bank&cluster=1&limit=500&cursor=0` | Filtered, keyset-paginated public locations; max 1,000 per page |
| `GET /api/density?limit=800` | GeoJSON density cells; max 1,000 cells |

The boundary is served as a static GeoJSON file from `/data/lagos-boundary.geojson`.
No Overpass request is made from a browser request.

## Deploy to Cloudflare

The Worker and frontend are configured together. Deployment requires a Cloudflare
account with Workers and D1 enabled.

1. Install dependencies and authenticate:

   ```powershell
   npm ci
   npx wrangler login
   ```

2. Create the production database:

   ```powershell
   npx wrangler d1 create lagosbiz-atlas
   ```

   Copy the returned database ID into the `DB` binding's `database_id` field in
   `wrangler.jsonc`. Keep the binding name `DB` and database name `lagosbiz-atlas`.

3. Apply schema and the licensed snapshot to D1:

   ```powershell
   npx wrangler d1 migrations apply lagosbiz-atlas --remote
   ```

4. Build and deploy the Worker with its static assets:

   ```powershell
   npm run deploy
   ```

5. Verify the deployed API at `/api/health` and the app at `/`. In the D1 dashboard,
   enable read replication when the expected read volume or global latency requires
   it. The Worker uses `withSession("first-unconstrained")` for replicated reads.

The default D1 ID is intentionally not a usable production ID. A Cloudflare identity
and a newly created database are required to publish. Never commit API tokens; use
Cloudflare's authenticated Wrangler session or repository secrets for automation.

## OSM data terms

The seed migration is a transformed OpenStreetMap database. © OpenStreetMap
contributors; ODbL terms apply to the data and derived database. The application's
independent source code is MIT licensed. See [OSM_DATA_LICENSE.md](data/OSM_DATA_LICENSE.md)
and the repository's [data provenance](../docs/data/PROVENANCE.md). The point coverage
is incomplete and uneven; lower mapped counts are not proof of lower business supply.

Regenerate the snapshot migration from a new retained experiment with
`python scripts/build_seed.py --experiment PATH --density PATH --metadata PATH`.
Record the extraction date and update the ODbL notice when replacing the snapshot.
