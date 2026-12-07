"""Capture genuine browser screenshots of the recorded Lagos analysis workflow.

Run from the repository root with Python + Playwright installed. The evidence page
reads the dated run artifacts and captures each real stage as a separate PNG.
"""

# ruff: noqa: E501 -- embedded HTML/CSS markup has intentionally long source lines.

from __future__ import annotations

import csv
import html
import json
import os
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RUN = ROOT / "artifacts" / "experiments" / "20261207T200854Z"
MAPS = ROOT / "artifacts" / "maps" / "20261207T200920Z"
METRICS = ROOT / "artifacts" / "metrics" / "evaluation_20261207T200311Z.csv"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def esc(value: object) -> str:
    return html.escape(str(value))


def file_link(path: Path, label: str | None = None) -> str:
    rel = Path(os.path.relpath(path, OUT)).as_posix()
    return f'<a href="{esc(rel)}">{esc(label or path.name)}</a>'


def figure(path: Path, caption: str, cls: str = "wide") -> str:
    rel = Path(os.path.relpath(path, OUT)).as_posix()
    return (
        f'<figure class="{cls}"><img src="{esc(rel)}" alt="{esc(caption)}">'
        f"<figcaption>{esc(caption)}</figcaption></figure>"
    )


def run_command(args: list[str]) -> str:
    env = os.environ.copy()
    env["UV_CACHE_DIR"] = str(ROOT / ".uv-cache")
    result = subprocess.run(
        args, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, timeout=180, check=False,
    )
    return f"$ {' '.join(args)}\n{result.stdout}\n[exit code: {result.returncode}]"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    quality = read_json(RUN / "data_quality.json")
    model = read_json(RUN / "kmeans.json")
    acquisition = read_json(ROOT / "data/raw/osm_businesses_5b2386663207.json")
    boundary = read_json(ROOT / "data/raw/lagos_boundary_provenance.json")
    raw = json.loads((ROOT / "data/raw/osm_businesses_20261207T200243Z.geojson").read_text(encoding="utf-8"))
    properties = raw["features"][0]["properties"]
    raw_rows = "".join(
        f"<tr><th>{esc(key)}</th><td>{esc(str(value)[:220])}</td></tr>"
        for key, value in list(properties.items())[:18]
    )
    categories = quality.get("category_counts", {})
    if not categories:
        categories = {"See complete quality report": file_link(RUN / "data_quality.json")}
    cat_rows = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in categories.items())
    summary_keys = [
        "raw_count", "valid_count", "removed_count", "duplicate_osm_id_count",
        "duplicate_geometry_count", "missing_or_nonfinite_coordinate_count",
        "invalid_coordinate_count", "invalid_geometry_count", "outside_boundary_count",
        "missing_name_count",
    ]
    quality_rows = "".join(
        f"<tr><th>{esc(k.replace('_', ' ').title())}</th><td>{esc(quality.get(k, 'n/a'))}</td></tr>"
        for k in summary_keys
    )
    with METRICS.open(newline="", encoding="utf-8") as stream:
        metric_data = list(csv.DictReader(stream))
    metric_rows = "".join(
        "<tr>" + "".join(f"<td>{esc(row.get(k, ''))}</td>" for k in
        ("k", "inertia", "silhouette", "davies_bouldin", "calinski_harabasz")) + "</tr>"
        for row in metric_data
    )
    output_files = [RUN / name for name in (
        "clustered.gpkg", "centroids.gpkg", "boundary.gpkg", "kmeans.joblib",
        "data_quality.json", "category_cluster_counts.csv", "REPORT.md",
    )]
    gis_rows = "".join(
        f"<tr><td>{file_link(p)}</td><td>{p.stat().st_size:,} bytes</td><td>Present</td></tr>"
        for p in output_files
    )
    category_figs = "".join(
        figure(RUN / "category_maps" / f"{name}.png", f"Actual OSM {name.replace('_', ' ')} category map", "tile")
        for name in ("bank", "restaurant", "supermarket", "pharmacy", "hotel", "other_commercial")
    )
    report = (RUN / "REPORT.md").read_text(encoding="utf-8")
    env_output = run_command(["uv", "run", "lagos-spatial", "check-environment"])
    test_output = run_command(["uv", "run", "pytest", "--basetemp=.pytest-tmp"])
    def command_card(content: str) -> str:
        return f"<pre>{esc(content)}</pre>"

    sections = [
        ("01-repository-architecture", "Repository architecture", "Project workflow and module boundaries", """
<div class="flow"><b>OSM / GeoJSON / GPKG / CSV</b><i>→</i><b>Acquire + preserve provenance</b><i>→</i><b>Validate + clean + project</b><i>→</i><b>K-Means + diagnostics</b><i>→</i><b>Maps + GIS + report</b></div>
<p>Implemented in <code>src/lagos_spatial/</code>, parameterized by <code>configs/default.yaml</code>; outputs are timestamped under <code>artifacts/</code>.</p>
<p>Architecture assessment: <a href="../../architecture/ASSESSMENT.md">GEEMu-inspired separation of workflow, references, examples, and checks</a>.</p>"""),
        ("02-environment-verification", "Environment verification", "Actual output from the environment check CLI", command_card(env_output)),
        ("03-data-acquisition", "Data acquisition", f"<p>{esc(acquisition['features'])} OSM features, retrieved {esc(acquisition['retrieved_utc'])} via {esc(acquisition['overpass_endpoint'])}/interpreter.</p><p>Boundary provenance: relation {esc(boundary.get('relation_id', '3718182'))}; source {esc(boundary.get('source', 'OpenStreetMap administrative boundary'))}.</p><p>Extract SHA-256: <code>{esc(acquisition['sha256_geojson'])}</code></p><p>Files: {file_link(ROOT / 'data/raw/osm_businesses_20261207T200243Z.geojson')} · {file_link(ROOT / 'data/raw/lagos_boundary_provenance.json')}</p>"),
        ("04-initial-raw-data", "Initial raw data", f"<p>First actual feature from the retained GeoJSON; {len(raw['features'])} raw features total.</p><table><tbody>{raw_rows}</tbody></table>"),
        ("05-data-cleaning", "Data cleaning", f"<p>Preprocessing quality summary from the recorded experiment.</p><table><tbody>{quality_rows}</tbody></table><p>Category counts:</p><table><tbody>{cat_rows}</tbody></table>"),
        ("06-geographic-validation", "Geographic validation", f"<p>Input boundary is the mapped Lagos level-4 administrative relation; all {quality['valid_count']} retained points passed the recorded boundary check. Analysis coordinates use {esc(model['analysis_crs'])}.</p>{figure(RUN / 'clusters.png', 'Actual cleaned business locations, cluster assignments, and boundary')}"),
        ("07-exploratory-analysis", "Exploratory analysis", f'<p>Real category-specific mapped-feature patterns. Counts vary with OSM category coverage.</p><div class="tiles">{category_figs}</div>'),
        ("08-kmeans-training", "K-Means training", f"<p>Recorded fit: K={model['k']}, n_init={model['n_init']}, seed={model['random_state']}, max_iter={model['max_iter']}, CRS={esc(model['analysis_crs'])}.</p><p>{esc(model['k_justification'])}</p>{figure(RUN / 'clusters.png', 'Cluster assignments from the recorded K-Means fit')}"),
        ("09-optimal-k-selection", "Candidate K selection", f"<p>Actual candidate-K diagnostic figure from the evaluation run. The plotted criteria are internal metrics and require interpretation.</p>{figure(ROOT / 'docs/figures/k_evaluation_20261207.png', 'Inertia, silhouette, Davies–Bouldin, and Calinski–Harabasz by K')}"),
        ("10-evaluation-results", "Evaluation results", f"<p>Metrics from the real 748-feature extraction. K=3 is a documented preliminary interpretive choice, not the metric optimum.</p><table><thead><tr><th>K</th><th>Inertia (m²)</th><th>Silhouette</th><th>Davies–Bouldin</th><th>Calinski–Harabasz</th></tr></thead><tbody>{metric_rows}</tbody></table><p>Initialization ARI: {model['initialization_stability']['pairwise_adjusted_rand_mean']:.3f} (5 runs). Resampling ARI: {model['resampling_stability']['pairwise_adjusted_rand_mean']:.3f} ± {model['resampling_stability']['pairwise_adjusted_rand_std']:.3f} (5 runs).</p>"),
        ("11-final-spatial-clusters", "Final spatial clusters", f"<p>Recorded K=3 map, with actual clipped boundary, features, and projected centroid output.</p>{figure(RUN / 'clusters.png', 'Final K-Means spatial cluster map')}{figure(RUN / 'dbscan_baseline.png', 'Recorded DBSCAN comparison baseline')}"),
        ("12-business-density", "Business-density analysis", f"<p>1 km cells clipped to Lagos boundary; counts are mapped representation, not census rates.</p>{figure(MAPS / 'density_grid.png', 'Mapped OSM feature counts per square kilometre')}"),
        ("13-gis-exports", "GIS exports", f"<p>Output files produced by the recorded run and checked for existence:</p><table><thead><tr><th>Artifact</th><th>Size</th><th>Check</th></tr></thead><tbody>{gis_rows}</tbody></table><p>GeoPackage layers can be opened in QGIS; their source files are linked above.</p>"),
        ("14-test-execution", "Test execution", "<p>Fresh test command executed while this evidence set was generated:</p>" + command_card(test_output)),
        ("15-final-report", "Final report", f"<p>Actual experiment report: {file_link(RUN / 'REPORT.md')}</p><pre>{esc(report)}</pre><p>Interactive map: {file_link(MAPS / 'overview.html')}</p>"),
    ]
    sections = [
        item if len(item) == 4 else (item[0], item[1], "Actual output from the recorded workflow", item[2])
        for item in sections
    ]

    nav = "".join(f'<a href="#{slug}">{title}</a>' for slug, title, _, _ in sections)
    body = "".join(
        f'<section id="{slug}" class="stage"><div class="eyebrow">Workflow evidence · {index:02d} / {len(sections):02d}</div>'
        f'<h2>{esc(title)}</h2><p class="subtitle">{esc(subtitle)}</p>{content}</section>'
        for index, (slug, title, subtitle, content) in enumerate(sections, 1)
    )
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Lagos spatial system · workflow evidence</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#eef2f7;color:#172331;font:16px/1.55 'Segoe UI',Arial,sans-serif}}header{{background:#102b3f;color:white;padding:34px max(calc((100vw - 1200px)/2),32px)}}header h1{{margin:0 0 6px;font-size:32px}}header p{{margin:0;color:#c9d7e0}}nav{{display:none}}main{{max-width:1200px;margin:26px auto;padding:0 20px}}.stage{{background:white;border:1px solid #dae2ea;border-radius:14px;box-shadow:0 4px 18px #1c32440b;margin:20px 0;padding:30px 34px;min-height:700px;break-inside:avoid}}.eyebrow{{text-transform:uppercase;letter-spacing:.12em;font-size:11px;font-weight:700;color:#1680a0}}h2{{font-size:30px;margin:4px 0}}.subtitle{{color:#617180;margin-top:0}}.flow{{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:55px 0;padding:28px;background:#f2f7fa;border-radius:12px}}.flow b{{background:#dceef3;padding:18px;border-radius:10px;text-align:center;max-width:170px}}.flow i{{font-size:25px;color:#1680a0}}table{{border-collapse:collapse;width:100%;margin:14px 0 24px;font-size:14px}}td,th{{text-align:left;padding:9px 12px;border-bottom:1px solid #e3e9ee}}th{{background:#f4f7f9}}pre{{white-space:pre-wrap;background:#101d2a;color:#dcecf3;padding:20px;border-radius:10px;font:13px/1.55 Consolas,monospace}}code{{background:#edf2f5;padding:2px 5px;border-radius:4px}}figure{{margin:18px 0}}figure img{{display:block;max-width:100%;height:auto;border-radius:8px;margin:auto}}figure.wide img{{max-height:500px}}figcaption{{text-align:center;color:#647383;font-size:13px;margin:8px}}.tiles{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}figure.tile{{margin:4px}}figure.tile img{{width:100%}}a{{color:#087b9b}}footer{{color:#667787;font-size:12px;padding:30px 0}}
</style></head><body><header><h1>Lagos Business Spatial Intelligence</h1><p>Evidence capture from the real OSM workflow · experiment 20261207T200854Z · captured from generated project outputs</p></header><nav>{nav}</nav><main>{body}<footer>Each PNG is a browser capture of the corresponding section in this evidence page. Values and figures are loaded from the retained project artifacts.</footer></main></body></html>"""
    evidence_html = OUT / "workflow_evidence.html"
    evidence_html.write_text(page, encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.goto(evidence_html.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        for slug, title, _, _ in sections:
            section = page.locator(f'[id="{slug}"]')
            section.screenshot(path=str(OUT / f"{slug}.png"), animations="disabled")
            print(f"Captured {title}: docs/screenshots/{slug}.png")
        browser.close()
    print(f"Evidence gallery: {evidence_html}")


if __name__ == "__main__":
    main()
