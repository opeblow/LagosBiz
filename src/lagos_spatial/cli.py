"""Command-line entry point for the reproducible research workflow."""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import logging
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import geopandas as gpd

from lagos_spatial.config import load_config

ROOT = Path.cwd()
CONFIG = ROOT / "configs" / "default.yaml"
LOG = logging.getLogger("lagos_spatial")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="lagos-spatial", description="Lagos OSM business spatial analysis"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check-environment")
    download = sub.add_parser("download-data")
    download.add_argument("--boundary", type=Path)
    validate = sub.add_parser("validate-data")
    validate.add_argument("--input", type=Path, required=True)
    validate.add_argument("--boundary", type=Path)
    train = sub.add_parser("train")
    train.add_argument("--input", type=Path, required=True)
    train.add_argument("--boundary", type=Path)
    train.add_argument("--k", type=int, required=True)
    train.add_argument(
        "--justification", required=True, help="Document why this K is retained for interpretation"
    )
    evaluate = sub.add_parser("evaluate")
    evaluate.add_argument("--input", type=Path, required=True)
    evaluate.add_argument("--boundary", type=Path)
    maps = sub.add_parser("generate-maps")
    maps.add_argument("--input", type=Path, required=True)
    maps.add_argument("--boundary", type=Path, required=True)
    report = sub.add_parser("report")
    report.add_argument("--experiment", type=Path, required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config(CONFIG)
    if args.command == "check-environment":
        print(json.dumps(_environment_report(config.analysis_crs), indent=2))
    elif args.command == "download-data":
        from lagos_spatial.data.acquisition import fetch_osm_businesses

        boundary = _boundary(args.boundary)
        tags: dict[str, list[str]] = {}
        for category_tags in (config.categories or {}).values():
            for key, values in category_tags.items():
                tags[key] = sorted(set(tags.get(key, []) + values))
        result = fetch_osm_businesses(boundary, tags, ROOT / "data/raw")
        output = ROOT / "data/raw" / f"osm_businesses_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.geojson"
        result.to_file(output, driver="GeoJSON")
        print(output)
    elif args.command == "validate-data":
        from lagos_spatial.preprocessing import (
            clean_businesses,
            read_businesses,
            save_quality_report,
        )

        boundary = _boundary(args.boundary)
        cleaned, quality = clean_businesses(
            read_businesses(args.input), boundary, config.analysis_crs, config.categories
        )
        run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        processed_path = ROOT / "data/processed" / f"businesses_cleaned_{run_id}.gpkg"
        quality_path = ROOT / "artifacts/reports" / f"data_quality_{run_id}.json"
        processed_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned.to_file(processed_path, driver="GPKG")
        quality["output_paths"] = {
            "processed": str(processed_path),
            "quality_report": str(quality_path),
        }
        save_quality_report(quality, quality_path)
        print(json.dumps(quality, indent=2))
    elif args.command == "train":
        import geopandas as gpd
        import sklearn
        from shapely.geometry import Point

        from lagos_spatial.models import (
            evaluate_partition,
            fit_dbscan,
            fit_kmeans,
            initialization_stability,
            resampling_stability,
            save_model,
        )
        from lagos_spatial.preprocessing import (
            clean_businesses,
            read_businesses,
            save_quality_report,
        )
        from lagos_spatial.spatial import category_counts
        from lagos_spatial.visualization import export_gis, save_cluster_map

        boundary = _boundary(args.boundary)
        cleaned, quality = clean_businesses(
            read_businesses(args.input), boundary, config.analysis_crs, config.categories
        )
        model, labels = fit_kmeans(
            cleaned, args.k, config.random_state, config.n_init, config.max_iter, config.tolerance
        )
        cleaned["cluster"] = labels
        cleaned["dbscan_cluster"] = fit_dbscan(
            cleaned, config.dbscan_eps_m, config.dbscan_min_samples
        )
        now = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        out = ROOT / "artifacts/experiments" / now
        out.mkdir(parents=True, exist_ok=False)
        metadata = {
            "experiment_id": now,
            "created_utc": datetime.now(UTC).isoformat(),
            "input": str(args.input),
            "input_sha256": _sha256(args.input),
            "boundary_source": str(args.boundary)
            if args.boundary
            else "OpenStreetMap administrative relation",
            "boundary_sha256": _sha256(args.boundary)
            if args.boundary
            else _sha256(ROOT / "data/raw/lagos_boundary_overpass.json"),
            "analysis_crs": config.analysis_crs,
            "configuration": asdict(config),
            "k": args.k,
            "k_justification": args.justification,
            "random_state": config.random_state,
            "n_init": config.n_init,
            "max_iter": config.max_iter,
            "tolerance": config.tolerance,
            "dbscan": {
                "eps_m": config.dbscan_eps_m,
                "min_samples": config.dbscan_min_samples,
            },
            "inertia": float(model.inertia_),
            "evaluation": evaluate_partition(
                cleaned,
                labels,
                float(model.inertia_),
                config.random_state,
                config.silhouette_sample_size,
            ),
            "initialization_stability": initialization_stability(
                cleaned,
                args.k,
                tuple(config.random_state + offset for offset in range(config.stability_runs)),
            ),
            "resampling_stability": resampling_stability(
                cleaned,
                args.k,
                tuple(config.random_state + offset for offset in range(config.stability_runs)),
            ),
            "silhouette_note": "see evaluate command",
            "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__},
            "outputs": {
                "model": str(out / "kmeans.joblib"),
                "clusters": str(out / "clustered.gpkg"),
                "centroids": str(out / "centroids.gpkg"),
                "category_counts": str(out / "category_cluster_counts.csv"),
            },
        }
        save_model(model, out / "kmeans.joblib", metadata)
        export_gis(cleaned, out / "clustered.gpkg")
        centroids = gpd.GeoDataFrame(
            {"cluster": range(args.k)},
            geometry=[Point(x, y) for x, y in model.cluster_centers_],
            crs=cleaned.crs,
        )
        export_gis(centroids, out / "centroids.gpkg")
        category_counts(cleaned).to_csv(out / "category_cluster_counts.csv", index=False)
        boundary.to_file(out / "boundary.gpkg", driver="GPKG")
        save_quality_report(quality, out / "data_quality.json")
        save_cluster_map(cleaned, boundary, out / "clusters.png", centroids=centroids)
        save_cluster_map(
            cleaned,
            boundary,
            out / "dbscan_baseline.png",
            title="DBSCAN baseline (noise labelled −1)",
            cluster_column="dbscan_cluster",
        )
        category_dir = out / "category_maps"
        for category, category_points in cleaned.groupby("category", dropna=False):
            if len(category_points) >= 2:
                safe_category = "".join(
                    character if character.isalnum() or character in "-_" else "_"
                    for character in str(category)
                )
                save_cluster_map(
                    category_points,
                    boundary,
                    category_dir / f"{safe_category}.png",
                    title=f"{category}: overall K-Means assignments",
                )
        print(out)
    elif args.command == "evaluate":
        from lagos_spatial.models import evaluate_k_range
        from lagos_spatial.preprocessing import clean_businesses, read_businesses
        from lagos_spatial.visualization import save_metric_plot

        boundary = _boundary(args.boundary)
        cleaned, _ = clean_businesses(
            read_businesses(args.input), boundary, config.analysis_crs, config.categories
        )
        metrics = evaluate_k_range(
            cleaned,
            config.k_values,
            config.random_state,
            config.silhouette_sample_size,
            config.n_init,
        )
        out = ROOT / "artifacts/metrics" / f"evaluation_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        metrics.to_csv(out, index=False)
        save_metric_plot(metrics, out.with_suffix(".png"))
        out.with_suffix(".json").write_text(
            json.dumps(
                {
                    "experiment_id": out.stem.removeprefix("evaluation_"),
                    "created_utc": datetime.now(UTC).isoformat(),
                    "input": str(args.input),
                    "input_sha256": _sha256(args.input),
                    "analysis_crs": config.analysis_crs,
                    "candidate_k": list(config.k_values),
                    "random_state": config.random_state,
                    "silhouette_sample_size": config.silhouette_sample_size,
                    "n_init": config.n_init,
                    "configuration": asdict(config),
                    "outputs": {
                        "metrics_csv": str(out),
                        "metrics_plot": str(out.with_suffix(".png")),
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(metrics.to_string(index=False))
    elif args.command == "generate-maps":
        import geopandas as gpd

        from lagos_spatial.spatial import square_grid_counts
        from lagos_spatial.visualization import (
            export_gis,
            save_cluster_map,
            save_density_map,
            save_interactive_map,
        )

        boundary = gpd.read_file(args.boundary)
        points = gpd.read_file(args.input)
        map_run = ROOT / "artifacts/maps" / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        map_run.mkdir(parents=True, exist_ok=False)
        save_cluster_map(points, boundary, map_run / "clusters.png")
        grid = square_grid_counts(points, config.grid_size_m, boundary)
        export_gis(grid, map_run / "density_grid.gpkg")
        save_density_map(grid, map_run / "density_grid.png")
        save_interactive_map(points, boundary, map_run / "overview.html", seed=config.random_state)
        print(map_run)
    elif args.command == "report":
        import geopandas as gpd

        metadata_path = args.experiment / "kmeans.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        points = gpd.read_file(args.experiment / "clustered.gpkg")
        quality_path = args.experiment / "data_quality.json"
        quality = json.loads(quality_path.read_text(encoding="utf-8"))
        report_path = args.experiment / "REPORT.md"
        report_path.write_text(
            f"# Experiment {metadata['experiment_id']}\n\n"
            f"- Input fingerprint: `{metadata['input_sha256']}`\n"
            f"- CRS: `{metadata['analysis_crs']}`\n"
            f"- K: {metadata['k']}\n- Random state: {metadata['random_state']}\n"
            f"- K justification: {metadata['k_justification']}\n"
            f"- Observations: {len(points)}\n- Inertia: {metadata['inertia']:.3f}\n"
            f"- Internal metrics: `{json.dumps(metadata['evaluation'], sort_keys=True)}`\n"
            f"- Initialization stability: "
            f"`{json.dumps(metadata['initialization_stability'], sort_keys=True)}`\n"
            f"- Resampling stability: "
            f"`{json.dumps(metadata['resampling_stability'], sort_keys=True)}`\n"
            f"- Retained records: {quality['valid_count']}\n\n"
            "Internal clustering indices do not establish scientific validity. "
            "Interpret mapped counts as OSM representation, not a complete business census.\n",
            encoding="utf-8",
        )
        print(report_path)
    return 0


def _boundary(path: Path | None) -> gpd.GeoDataFrame:
    import geopandas as gpd

    if path:
        return gpd.read_file(path)
    from lagos_spatial.data.acquisition import fetch_lagos_boundary

    return fetch_lagos_boundary(ROOT / "data/raw")


def _environment_report(analysis_crs: str) -> dict[str, Any]:
    """Report dependency metadata and real importability without aborting on DLL policy failures."""
    modules = {
        "numpy": "numpy",
        "pandas": "pandas",
        "geopandas": "geopandas",
        "shapely": "shapely",
        "pyproj": "pyproj",
        "scikit-learn": "sklearn",
        "matplotlib": "matplotlib",
        "osmnx": "osmnx (optional)",
    }
    checks = {}
    for distribution, module in modules.items():
        try:
            version = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            version = None
        try:
            importlib.import_module(module.replace(" (optional)", ""))
            importable = True
            error = None
        except Exception as exc:
            importable = False
            error = f"{type(exc).__name__}: {exc}"
        checks[distribution] = {"version": version, "importable": importable, "error": error}
    return {
        "python": platform.python_version(),
        "analysis_crs": analysis_crs,
        "cpu_count": __import__("os").cpu_count(),
        "dependencies": checks,
    }


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
