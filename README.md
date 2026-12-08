# LagosBiz Atlas

**Project:** Lagos Business Spatial Intelligence  
**Research title:** *Application of K-Means Clustering in Identifying Spatial Patterns of Business Locations in Lagos State, Nigeria.*

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![License](https://img.shields.io/badge/License-MIT-green) ![Research status](https://img.shields.io/badge/Research-real%20OSM%20run-blue)

**A reproducible, CPU-first geospatial machine-learning system for exploring where OpenStreetMap (OSM) has mapped businesses across Lagos State, Nigeria.** It acquires or imports business locations, checks and prepares the spatial data, evaluates and fits K-Means models, then produces maps, GIS files, quality reports, and a reproducible experiment record.

> The documented research run used 748 real OSM features retrieved on 2026-12-07 UTC. OSM coverage is incomplete and uneven. Results describe mapped representation at that time, not a complete business census or verified commercial districts. Tests use separate synthetic fixtures.

## Table of contents

- [The problem](#the-problem)
- [The product and how it helps](#the-product-and-how-it-helps)
- [Who it is for](#who-it-is-for)
- [How the system works](#how-the-system-works)
- [LagosBiz Atlas web product](#lagosbiz-atlas-web-product)
- [Architecture diagram](#architecture-diagram)
- [How it was built](#how-it-was-built)
- [Where the data comes from](#where-the-data-comes-from)
- [Data processing and spatial reference](#data-processing-and-spatial-reference)
- [Machine-learning methodology](#machine-learning-methodology)
- [Quick start](#quick-start)
- [Run the analysis](#run-the-analysis)
- [Outputs](#outputs)
- [Example research results](#example-research-results)
- [Screenshots and workflow evidence](#screenshots-and-workflow-evidence)
- [Project structure](#project-structure)
- [Validation and tests](#validation-and-tests)
- [Limitations and responsible interpretation](#limitations-and-responsible-interpretation)
- [Documentation and citation](#documentation-and-citation)

## The problem

Business locations are not spread evenly across a large, diverse region such as Lagos. Researchers and planners need ways to explore spatial patterns, compare business categories, and test whether apparent concentrations persist under different analytical choices.

That analysis is difficult to reproduce when source data, cleaning decisions, coordinate systems, model settings, and map outputs live in separate scripts or notebooks. It is also easy to overstate what a public map can show: OpenStreetMap is community-maintained, and an area with fewer mapped businesses may simply have less complete mapping.

## The product and how it helps

Lagos Business Spatial Intelligence packages the research workflow as a documented Python command-line application. It gives an analyst a traceable path from source data to spatial outputs:

- **Acquire or import data.** Download OSM business features and a Lagos administrative boundary, or use local GeoJSON, GeoPackage, or CSV inputs.
- **Check and prepare the data.** Report missing or invalid coordinates and geometries, duplicates, category counts, unnamed records, and features outside the study boundary. Keep valid unnamed businesses.
- **Analyze locations in metres.** Transform geographic coordinates to UTM Zone 31N (EPSG:32631) before Euclidean clustering.
- **Compare model choices.** Evaluate candidate K values using inertia, silhouette, Davies–Bouldin, and Calinski–Harabasz metrics. Record the chosen K and its human-readable justification.
- **Describe patterns in complementary ways.** Produce K-Means clusters, a DBSCAN comparison, category maps, and a boundary-clipped grid of mapped-feature counts.
- **Keep the work auditable.** Save input fingerprints, configuration, quality reports, model metadata, metrics, maps, and GIS layers with each experiment.

The software helps researchers inspect and communicate patterns. It does not decide where businesses should be placed, infer demand, or label communities as underserved.

## Who it is for

The system is designed for students, researchers, GIS analysts, and urban-data practitioners who need a reproducible starting point for spatial clustering of mapped business locations. It runs locally on a CPU and uses open-source Python geospatial libraries; no GPU, paid API, or proprietary GIS product is required. QGIS can be used optionally to inspect exported GeoPackage files.

## How the system works

```mermaid
flowchart LR
  A[OSM or local files] --> B[Acquire and preserve provenance]
  C[YAML configuration] --> D[Validate, clean, deduplicate]
  B --> D
  D --> E[Clip to boundary and project to UTM]
  E --> F[Evaluate K and fit K-Means]
  E --> G[Grid density and category analysis]
  F --> H[Maps, reports, model, GIS layers]
  G --> H
```

The stages are available through the `lagos-spatial` CLI: `check-environment`, `download-data`, `validate-data`, `evaluate`, `train`, `report`, and `generate-maps`. See [the methods documentation](docs/methodology/METHODS.md) for detailed methodological choices.

## LagosBiz Atlas web product

The research workflow now powers a public-facing product, **LagosBiz Atlas**. The
web application gives people a polished way to explore mapped business locations,
filter by business type, compare spatial clusters, inspect mapped-density cells, and
read how the model reached its assignments. The AI/ML engine is the repository's
real K-Means spatial model; it is explainable unsupervised clustering, not a
generative chatbot or a demand forecast.

The React and TypeScript frontend is served as Cloudflare Worker static assets. Its
same-origin, read-only API is connected to Cloudflare D1, seeded from the documented
748-feature OSM snapshot. API responses use edge caching, indexed D1 queries, input
validation, and bounded keyset pagination. The D1 session interface can use Cloudflare
read replicas. See the [web app setup and deployment guide](web/README.md) for local
development, the data schema, API routes, Cloudflare deployment, and scaling limits.

### Landing page

![LagosBiz Atlas landing page](web/docs/screenshots/atlas-landing.png)

The homepage introduces the location-pattern problem, real snapshot counts, the
interactive map, and what K-Means can responsibly say.

### Business explorer

![LagosBiz Atlas business explorer](web/docs/screenshots/atlas-explore.png)

The explorer draws the Lagos boundary and real mapped features, with category and
cluster filters, cluster or density layers, a business mix, and OSM attribution.

### AI pattern analysis

![LagosBiz Atlas pattern analysis](web/docs/screenshots/atlas-patterns.png)

The patterns page connects K-Means assignments to cluster size, centroid location,
silhouette and resampling checks, with clear limits on interpretation.

### Method and data provenance

![LagosBiz Atlas methodology page](web/docs/screenshots/atlas-method.png)

The method page explains coordinate projection, the distance-based model, metric
tradeoffs, the dated snapshot, and ODbL attribution.

### Responsive mobile landing page

![LagosBiz Atlas mobile landing page](web/docs/screenshots/atlas-mobile.png)

The mobile view adapts the same ivory, charcoal, and saffron visual system for a
narrow screen; browser checks verify no horizontal overflow at 390 px.

## Architecture diagram

![LagosBiz Atlas system architecture](docs/figures/lagosbiz_atlas_architecture.png)

The diagram shows the flow from OSM or local files through acquisition, quality checks, spatial preprocessing, machine-learning and density analysis, and reproducible GIS/report outputs. Model settings come from the YAML configuration.

## How it was built

The project separates data access, preprocessing, modeling, spatial summaries, visualization, and CLI orchestration. This makes the research steps inspectable and keeps configuration out of the model implementation.

| Area | Implementation |
|---|---|
| Language and packaging | Python 3.11+, `uv`, Hatchling |
| Spatial data | GeoPandas, Shapely, PyProj |
| OSM acquisition | OSMnx and Overpass; optional dependency for live downloads |
| Modeling | scikit-learn K-Means and DBSCAN |
| Maps and outputs | Matplotlib, GeoPackage, optional Folium interactive HTML |
| Configuration | YAML files under `configs/` |
| Quality checks | pytest, Ruff, mypy, GitHub Actions |

K-Means uses k-means++ initialization, 20 starts, a fixed random seed, and projected metre coordinates. Candidate-K diagnostics are treated as internal summaries, not proof of model accuracy. Repeated initializations and seeded resampling provide sensitivity checks. A 1 km grid analysis is computed separately from clustering.

The repository adapts the layered documentation and reproducibility ideas assessed in [the GEEMu architecture review](docs/architecture/ASSESSMENT.md), without bringing in Earth Engine dependencies.

## Where the data comes from

The live-data path uses OpenStreetMap features through OSMnx and the Overpass API. The configured query collects selected `amenity`, `shop`, and `tourism` tags for banks/ATMs, restaurants, supermarkets, pharmacies, hotels, and other configured commercial categories. The extraction is cached, timestamped, and accompanied by the query, source endpoint, and SHA-256 fingerprint. Researchers can use a local GeoJSON, GeoPackage, or coordinate-based CSV instead.

The study boundary is resolved from the OSM level-4 administrative relation named Lagos (relation 3718182 in the documented run). This is a community-mapped boundary, not a surveyed legal boundary. The dated run retrieved its boundary and business records on 2026-12-07 UTC from the Africa Overpass mirror at `https://ovp.dresel.systems/api-af/interpreter`. Data attribution and ODbL terms are separate from the project’s MIT software license; see [data provenance](docs/data/PROVENANCE.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Data processing and spatial reference

The preprocessing stage reads the source format, checks coordinates and geometries, normalizes configured categories, removes repeated OSM IDs and exact duplicate geometries deterministically, clips features to the study boundary, and records every decision in a quality report. Valid unnamed records are retained. Original longitude/latitude attributes remain available after reprojection. The documented extract had 748 input features; all 748 passed these checks, and 60 unnamed records were retained.

Input locations are in WGS84 (EPSG:4326) and are projected to UTM Zone 31N (EPSG:32631) for distance-based modeling. K-Means rejects non-projected coordinate systems and projected axes that are not measured in metres. The boundary and extraction source are recorded so that researchers can replace the community-mapped boundary when their study requires an authoritative one.

## Machine-learning methodology

This is an **unsupervised spatial clustering** workflow: it uses projected location coordinates only, has no labeled outcome variable, and does not claim predictive accuracy. K-Means uses k-means++ initialization, Lloyd’s algorithm, 20 starts, seed 42, a maximum of 300 iterations, and tolerance `0.0001` in the recorded run. Candidate values K=2 through K=10 are evaluated.

The system reports four complementary internal diagnostics: inertia (lower is better and generally decreases with K), silhouette (higher is better), Davies–Bouldin (lower is better), and Calinski–Harabasz (higher is better). Silhouette uses a configured seeded sample and records its sample size. No metric alone automatically declares the scientific optimum. The model record stores the chosen K and its explicit justification, configuration, input fingerprint, package versions, fitted model, labels, and projected centroids.

The training run checks sensitivity across five random initializations and five seeded 80% resamples; each resample model predicts the full observed set before pairwise adjusted Rand comparisons. DBSCAN is included as a contrast with recorded distance and minimum-sample parameters. These checks assess computational sensitivity and partition geometry, not validity against independent business ground truth. The implementation and tests cover fitting, prediction from the serialized scikit-learn estimator, evaluation, stability, model persistence, and an offline CLI pipeline.

## Quick start

Requirements: Python 3.11 or newer and [`uv`](https://docs.astral.sh/uv/). In Windows PowerShell, from the repository directory:

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
uv sync --extra dev --extra osm --extra maps
uv run lagos-spatial check-environment
```

The local cache setting avoids relying on a machine-wide uv cache. The core analysis is CPU-first. The `osm` extra enables live OSM downloads; `maps` enables interactive Folium maps; `dev` installs test and static-analysis tools.

## Run the analysis

### Option A: Download current OSM data

Live downloads require internet access and availability of a public Overpass service. The command prints the path of the downloaded GeoJSON; use that path in the following steps.

```powershell
uv run lagos-spatial download-data
$inputGeoJson = "data/raw/osm_businesses_<timestamp>.geojson"

uv run lagos-spatial validate-data --input $inputGeoJson
uv run lagos-spatial evaluate --input $inputGeoJson
uv run lagos-spatial train `
  --input $inputGeoJson `
  --k 3 `
  --justification "Document the candidate metrics, cluster sizes, stability, and map interpretation."
```

Replace `<timestamp>` with the filename printed by `download-data`. Review the candidate metrics and cluster sizes before selecting K; `3` above is an example, not a universal optimum. Training creates a timestamped experiment directory under `artifacts/experiments/` and records the justification.

### Option B: Use local data offline

Provide a business GeoJSON, GeoPackage, or CSV containing longitude and latitude, plus a boundary GeoJSON or GeoPackage:

```powershell
$inputGeoJson = "data/raw/businesses.geojson"
$boundaryFile = "data/external/lagos.gpkg"

uv run lagos-spatial validate-data --input $inputGeoJson --boundary $boundaryFile
uv run lagos-spatial evaluate --input $inputGeoJson --boundary $boundaryFile
uv run lagos-spatial train `
  --input $inputGeoJson `
  --boundary $boundaryFile `
  --k 5 `
  --justification "Explain the metric, cluster-size, stability, and geographic interpretation tradeoffs."
```

### Review a completed experiment

Use the run ID printed by `train` to create a report and maps. Each run contains its own `boundary.gpkg`:

```powershell
$run = "artifacts/experiments/<run-id>"
uv run lagos-spatial report --experiment $run
uv run lagos-spatial generate-maps `
  --input "$run/clustered.gpkg" `
  --boundary "$run/boundary.gpkg"
```

Base tiles in interactive maps need internet access. Static figures and GIS files are generated locally.

### Reproduce the documented run

The dated input extract and complete outputs for the run described below are in the local, gitignored `data/` and `artifacts/` directories. The README’s shareable figures are under `docs/figures/`. To reproduce the workflow from a fresh checkout, download a new dated extract or supply your own licensed data.

## Outputs

Each training run creates a timestamped directory under `artifacts/experiments/` with the clustered business features, centroids, boundary, serialized model, K-Means metadata, quality report, category counts, static maps, and a Markdown experiment report. Evaluation tables and maps are written under `artifacts/metrics/`; density grids and interactive maps are under `artifacts/maps/`. GeoPackage outputs can be inspected with QGIS or Python tools.

The architecture image can be regenerated with `uv run python docs/architecture/create_architecture_diagram.py` after installing the project dependencies.

Raw downloads and provenance are kept in `data/raw/`. The full research outputs and downloaded dataset are gitignored to avoid committing large or license-sensitive data by default. Selected figures are checked into `docs/figures/` for the README.

## Example research results

The example run retrieved 748 OSM features on 2026-12-07 UTC, using the community-mapped Lagos level-4 administrative relation (OSM relation 3718182). All 748 passed the recorded preprocessing checks; 60 valid records had no business name and were retained. These are observations about that extract, not an estimate of all businesses in Lagos.

| Category | Mapped features |
|---|---:|
| Restaurant | 205 |
| Bank / ATM | 202 |
| Hotel | 138 |
| Supermarket | 81 |
| Other commercial | 81 |
| Pharmacy | 41 |

The experiment retained K=3 as a preliminary interpretive choice, with clusters of 396, 281, and 71 features. K=7 scored better on silhouette and Davies–Bouldin, but split the data into very small groups (one with only 3 features). K=3 is therefore a documented tradeoff, not an automatically optimal result. Five initialization runs had mean pairwise adjusted Rand index (ARI) 1.000; five seeded 80% resamples had mean ARI 0.827 (SD 0.095). These stability checks do not provide external validation.

The 1 km density grid contains 2,862 boundary-clipped cells, of which 200 contain mapped features. The maximum cell rate was 53 mapped features per km². The DBSCAN baseline (`eps=1,000 m`, `min_samples=10`) labelled 212 features as noise and found nine non-noise groups.

### Candidate K diagnostics

![Candidate K metrics](docs/figures/k_evaluation_20261207.png)

The figure compares inertia, silhouette, Davies–Bouldin, and Calinski–Harabasz scores for K=2 through K=10. These are internal metrics, not accuracy measurements.

### K-Means spatial clusters

![Lagos business-location clusters](docs/figures/lagos_kmeans_clusters_20261207.png)

The map shows the preliminary K=3 assignments and projected centroids over the OSM boundary; it does not establish verified business districts.

### Mapped-feature density

![Mapped business density](docs/figures/lagos_mapped_density_20261207.png)

The map shows mapped OSM counts per square kilometre on 1 km cells clipped to the study boundary. Low values indicate low mapped representation only.

## Screenshots and workflow evidence

These 15 Chromium screenshots document the implementation stages. The environment and test panels contain actual command output from the capture run; the other panels render real run files and figures. Every screenshot includes a description. Open the [evidence gallery](docs/screenshots/workflow_evidence.html) or the [screenshot guide](docs/screenshots/README.md) for the complete set.

Regenerate the screenshots from the repository root with Python, Playwright, and its Chromium browser installed:

```powershell
python docs/screenshots/capture_workflow_evidence.py
```

<details>
<summary>01 · Repository architecture</summary>

![Repository architecture workflow](docs/screenshots/01-repository-architecture.png)

This screenshot summarizes the implemented data, processing, modeling, and output flow.
</details>

<details>
<summary>02 · Environment verification</summary>

![Environment check CLI output](docs/screenshots/02-environment-verification.png)

This screenshot shows the actual `check-environment` command output from capture time.
</details>

<details>
<summary>03 · Data acquisition</summary>

![OSM acquisition provenance](docs/screenshots/03-data-acquisition.png)

This screenshot records the OSM extract timestamp, endpoint, boundary provenance, and hash.
</details>

<details>
<summary>04 · Initial raw data</summary>

![Raw OSM feature properties](docs/screenshots/04-initial-raw-data.png)

This screenshot displays properties from the first feature in the preserved raw GeoJSON.
</details>

<details>
<summary>05 · Data cleaning</summary>

![Preprocessing quality summary](docs/screenshots/05-data-cleaning.png)

This screenshot reports the recorded data-quality and category counts after preprocessing.
</details>

<details>
<summary>06 · Geographic validation</summary>

![Lagos boundary and validated feature map](docs/screenshots/06-geographic-validation.png)

This screenshot pairs the recorded boundary validation result with the actual spatial map.
</details>

<details>
<summary>07 · Exploratory analysis</summary>

![Business category maps](docs/screenshots/07-exploratory-analysis.png)

This screenshot shows six real category-specific maps generated from the OSM extract.
</details>

<details>
<summary>08 · K-Means training</summary>

![K-Means run configuration and map](docs/screenshots/08-kmeans-training.png)

This screenshot presents the recorded model settings, K justification, and fitted clusters.
</details>

<details>
<summary>09 · Candidate K selection</summary>

![Candidate K diagnostic figure](docs/screenshots/09-optimal-k-selection.png)

This screenshot shows the actual four-metric candidate-K figure.
</details>

<details>
<summary>10 · Evaluation results</summary>

![Candidate K metrics and stability](docs/screenshots/10-evaluation-results.png)

This screenshot shows the recorded metrics table and initialization/resampling stability values.
</details>

<details>
<summary>11 · Final spatial clusters</summary>

![K-Means clusters and DBSCAN comparison](docs/screenshots/11-final-spatial-clusters.png)

This screenshot shows the final K-Means map and the DBSCAN baseline map.
</details>

<details>
<summary>12 · Business-density analysis</summary>

![Mapped density grid](docs/screenshots/12-business-density.png)

This screenshot shows the generated 1 km mapped-feature density grid clipped to Lagos.
</details>

<details>
<summary>13 · GIS exports</summary>

![GIS outputs and file integrity](docs/screenshots/13-gis-exports.png)

This screenshot lists the GeoPackage, model, quality report, category counts, and report files present in the experiment.
</details>

<details>
<summary>14 · Test execution</summary>

![Pytest execution output](docs/screenshots/14-test-execution.png)

This screenshot shows the actual pytest command and result from capture time.
</details>

<details>
<summary>15 · Final report</summary>

![Final experiment report](docs/screenshots/15-final-report.png)

This screenshot displays the generated experiment report and interactive-map link.
</details>

## Project structure

```text
lagos-business-spatial-intelligence/
├── .github/
│   └── workflows/                 # CI and dependency review automation
├── configs/
│   ├── categories.yaml            # Business-category taxonomy
│   └── default.yaml               # CRS, model, density, and evaluation settings
├── data/                          # Local data; ignored by Git
│   ├── raw/                       # Original OSM downloads and provenance
│   └── processed/                 # Cleaned, projected datasets
├── docs/
│   ├── architecture/              # Architecture assessment
│   ├── data/                      # Provenance and data dictionary
│   ├── experiments/               # Experiment log
│   ├── figures/                   # Shareable research figures
│   ├── methodology/               # Methods, limitations, and ethics
│   ├── reproducibility/           # Reproduction guidance
│   └── screenshots/               # 15 workflow screenshots and capture utility
├── artifacts/                     # Local model, metrics, reports, maps; ignored by Git
│   ├── experiments/               # Timestamped model runs and GIS exports
│   ├── maps/                      # Density grids and interactive maps
│   ├── metrics/                   # Candidate-K tables and figures
│   └── reports/                   # Validation and quality reports
├── src/lagos_spatial/
│   ├── data/acquisition.py        # OSM and boundary acquisition
│   ├── cli.py                     # Command-line workflow
│   ├── config.py                  # YAML configuration loading
│   ├── models.py                  # K-Means, DBSCAN, evaluation, stability
│   ├── preprocessing.py           # Import, validation, cleaning, CRS handling
│   ├── spatial.py                 # Density grids and category summaries
│   └── visualization.py           # Maps and GIS export
├── tests/                         # Deterministic synthetic unit/integration tests
├── pyproject.toml                 # Package metadata and tooling configuration
├── uv.lock                        # Locked Python dependencies
└── README.md                      # Product overview and operating guide
```

## Validation and tests

Run the code-quality checks and tests from the repository root:

```powershell
uv run ruff check .
uv run mypy src/lagos_spatial
uv run pytest --basetemp=.pytest-tmp
```

The current suite has 9 passing tests, including an end-to-end pipeline using small synthetic fixtures. CI does not contact Overpass. For OSM attribution and licensing details, see [third-party notices](THIRD_PARTY_NOTICES.md).

## Limitations and responsible interpretation

- OSM is community-contributed. Missing mapped features do not mean businesses are absent.
- The resolved Lagos boundary is an OSM administrative relation, not a legal survey boundary. Supply an authoritative licensed boundary when the study requires one.
- K-Means partitions points by Euclidean distance in the selected projected CRS; clusters are not automatically commercial districts or service areas.
- Inertia and internal clustering metrics cannot establish real-world accuracy. The example K choice is preliminary and should be validated against domain knowledge and independent data.
- Mapped counts are not normalized by population, land area, demand, or other denominators.
- Category tags can be incomplete, inconsistent, or misclassified.

See [methodology](docs/methodology/METHODS.md), [limitations](docs/methodology/LIMITATIONS.md), [ethical interpretation](docs/methodology/ETHICS.md), and [data provenance](docs/data/PROVENANCE.md) for details.

## Documentation and citation

For interfaces and schemas, see the [API guide](docs/API.md) and [data dictionary](docs/data/DATA_DICTIONARY.md). Cite the project using [CITATION.cff](CITATION.cff). The software is MIT-licensed; OSM data is governed separately by its attribution and ODbL terms. Attribute data as “© OpenStreetMap contributors.”

For future research, use dated and traceable data, assess category completeness and positional quality, test sensitivity to K and resampling, choose defensible denominators for area comparisons, and seek external validation before making substantive claims.
