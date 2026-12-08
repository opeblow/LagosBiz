"""Build a Cloudflare D1 migration from a retained OSM experiment snapshot.

Requires the project GeoPandas environment. The default input paths point to the
documented 7 December 2026 run; pass explicit paths to regenerate from another run.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXPERIMENT = ROOT / "artifacts/experiments/20261207T200854Z"
DEFAULT_DENSITY = ROOT / "artifacts/maps/20261207T200920Z/density_grid.gpkg"
DEFAULT_METADATA = DEFAULT_EXPERIMENT / "kmeans.json"
DEFAULT_OUTPUT = ROOT / "web/migrations/0002_seed_snapshot.sql"
SNAPSHOT_DATE = "2026-12-07"


def sql_text(value: object | None) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def sql_number(value: object) -> str:
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "NULL"
    return repr(float(value))


def insert_rows(table: str, columns: list[str], rows: list[tuple[str, ...]]) -> str:
    if not rows:
        return ""
    columns_sql = ", ".join(columns)
    statements = []
    for start in range(0, len(rows), 100):
        values = ",\n".join(
            "(" + ", ".join(row) + ")" for row in rows[start : start + 100]
        )
        statements.append(
            f"INSERT INTO {table} ({columns_sql}) VALUES\n{values};"
        )
    return "\n\n".join(statements)


def build_seed(experiment: Path, density_path: Path, metadata_path: Path, output: Path) -> None:
    points = gpd.read_file(experiment / "clustered.gpkg")
    centroids = gpd.read_file(experiment / "centroids.gpkg").to_crs("EPSG:4326")
    boundary = gpd.read_file(experiment / "boundary.gpkg").to_crs("EPSG:4326")
    metadata: dict[str, Any] = json.loads(metadata_path.read_text(encoding="utf-8"))
    run_id = str(metadata["experiment_id"])
    snapshot_date = str(metadata["created_utc"])[:10]

    location_rows: list[tuple[str, ...]] = []
    for _, row in points.iterrows():
        tags = [
            f"{key}={row[key]}"
            for key in ("amenity", "shop", "tourism")
            if key in row and row[key] is not None and not pd.isna(row[key])
        ]
        location_rows.append(
            (
                sql_text(row["osm_id"]),
                sql_text(row.get("name")),
                sql_text(row["category"]),
                sql_text(";".join(tags)),
                str(int(row["cluster"])),
                str(int(row["dbscan_cluster"])),
                sql_number(row["longitude_wgs84"]),
                sql_number(row["latitude_wgs84"]),
                sql_number(row.geometry.x),
                sql_number(row.geometry.y),
                sql_text(snapshot_date),
            )
        )

    cluster_counts = points.groupby("cluster").size().to_dict()
    centroid_rows = []
    for _, row in centroids.sort_values("cluster").iterrows():
        projected = row.geometry
        geographic = row.geometry
        projected = gpd.GeoSeries([row.geometry], crs=centroids.crs).to_crs("EPSG:32631").iloc[0]
        centroid_rows.append(
            (
                str(int(row["cluster"])),
                str(int(cluster_counts[int(row["cluster"])])),
                sql_number(geographic.x),
                sql_number(geographic.y),
                sql_number(projected.x),
                sql_number(projected.y),
            )
        )

    density = gpd.read_file(density_path).to_crs("EPSG:4326")
    density_rows = []
    for _, row in density.loc[density["business_count"] > 0].iterrows():
        geometry = json.dumps(row.geometry.__geo_interface__, separators=(",", ":"))
        density_rows.append(
            (
                str(int(row["cell_id"])),
                str(int(row["business_count"])),
                sql_number(row["area_km2"]),
                sql_number(row["businesses_per_km2"]),
                sql_text(geometry),
            )
        )

    evaluation = metadata["evaluation"]
    stability = metadata["initialization_stability"]
    resampling = metadata["resampling_stability"]
    justification = str(metadata["k_justification"])
    run_row = (
        sql_text(run_id),
        sql_text(snapshot_date),
        sql_text("OpenStreetMap contributors"),
        str(int(evaluation["observations"])),
        str(int(metadata["k"])),
        sql_text(metadata["analysis_crs"]),
        sql_number(evaluation["silhouette"]),
        sql_number(evaluation["davies_bouldin"]),
        sql_number(evaluation["calinski_harabasz"]),
        sql_number(metadata["inertia"]),
        sql_number(stability["pairwise_adjusted_rand_mean"]),
        sql_number(resampling["pairwise_adjusted_rand_mean"]),
        sql_number(resampling["pairwise_adjusted_rand_std"]),
        sql_text(justification),
    )

    sections = [
        "-- Derived ODbL database. See web/data/OSM_DATA_LICENSE.md.",
        f"-- Source experiment: {run_id}; retrieved {snapshot_date} UTC.",
        "BEGIN TRANSACTION;",
        insert_rows(
            "analysis_runs",
            [
                "run_id", "snapshot_date", "source", "observations", "k", "analysis_crs",
                "silhouette", "davies_bouldin", "calinski_harabasz", "inertia",
                "initialization_ari", "resampling_ari", "resampling_ari_std", "justification",
            ],
            [run_row],
        ),
        insert_rows(
            "business_locations",
            [
                "osm_id", "business_name", "category", "source_tag", "cluster_id",
                "dbscan_cluster_id", "longitude", "latitude", "easting_m", "northing_m",
                "snapshot_date",
            ],
            location_rows,
        ),
        insert_rows(
            "cluster_centroids",
            ["cluster_id", "member_count", "longitude", "latitude", "easting_m", "northing_m"],
            centroid_rows,
        ),
        insert_rows(
            "density_cells",
            ["cell_id", "feature_count", "area_km2", "per_km2", "geometry_json"],
            density_rows,
        ),
        "COMMIT;",
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n\n".join(section for section in sections if section) + "\n", encoding="utf-8")
    boundary_path = ROOT / "web/public/data/lagos-boundary.geojson"
    boundary_path.parent.mkdir(parents=True, exist_ok=True)
    boundary.to_file(boundary_path, driver="GeoJSON")
    print(
        f"Wrote {output}: {len(location_rows)} locations, {len(centroid_rows)} centroids, "
        f"{len(density_rows)} occupied density cells"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=DEFAULT_EXPERIMENT)
    parser.add_argument("--density", type=Path, default=DEFAULT_DENSITY)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build_seed(args.experiment, args.density, args.metadata, args.output)


if __name__ == "__main__":
    main()
