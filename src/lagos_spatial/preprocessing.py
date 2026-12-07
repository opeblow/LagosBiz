"""Auditable import, cleaning, and metric projection of business records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd


def read_businesses(path: Path) -> gpd.GeoDataFrame:
    """Read GeoJSON/GPKG or tabular CSV (requiring longitude and latitude)."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(path)
        lon = _find_column(frame.columns, ("lon", "longitude", "x"))
        lat = _find_column(frame.columns, ("lat", "latitude", "y"))
        return gpd.GeoDataFrame(
            frame, geometry=gpd.points_from_xy(frame[lon], frame[lat]), crs="EPSG:4326"
        )
    if suffix in {".gpkg", ".geojson", ".json"}:
        return gpd.read_file(path)
    raise ValueError("Supported inputs are CSV, GeoJSON, and GeoPackage")


def clean_businesses(
    raw: gpd.GeoDataFrame,
    boundary: gpd.GeoDataFrame,
    analysis_crs: str = "EPSG:32631",
    taxonomy: dict[str, dict[str, list[str]]] | None = None,
) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Clean records deterministically and return a machine-readable audit report."""
    if raw.crs is None or boundary.crs is None:
        raise ValueError("Both input records and boundary must declare a CRS")
    original_count = len(raw)
    raw_missingness = {str(k): int(v) for k, v in raw.isna().sum().items()}
    if raw.empty:
        empty = raw.to_crs(analysis_crs).copy()
        report: dict[str, Any] = {
            "raw_count": 0,
            "valid_count": 0,
            "removed_count": 0,
            "duplicate_osm_id_count": 0,
            "duplicate_geometry_count": 0,
            "outside_boundary_count": 0,
            "missing_or_nonfinite_coordinate_count": 0,
            "invalid_coordinate_count": 0,
            "empty_geometry_count": 0,
            "invalid_geometry_count": 0,
            "missing_name_count": 0,
            "raw_missingness": raw_missingness,
            "missingness": {},
            "category_counts": {},
            "analysis_crs": analysis_crs,
            "spatial_bounds_wgs84": [],
            "decisions": ["empty input; no observations processed"],
        }
        return empty, report
    frame = raw.copy().reset_index(drop=True)
    if "osm_id" not in frame.columns:
        for candidate in ("id", "element_id"):
            if candidate in frame.columns:
                frame["osm_id"] = frame[candidate]
                break
    empty_geometry_count = int((frame.geometry.isna() | frame.geometry.is_empty).sum())
    invalid_geometry_count = int((~frame.geometry.is_valid).sum())
    if invalid_geometry_count:
        frame.geometry = frame.geometry.make_valid()
    frame = frame.loc[frame.geometry.notna() & ~frame.geometry.is_empty].copy()
    frame["geometry"] = frame.geometry.apply(
        lambda geom: geom if geom.geom_type == "Point" else geom.representative_point()
    )
    input_xy = np.array([(point.x, point.y) for point in frame.geometry], dtype=float).reshape(
        -1, 2
    )
    finite_input = np.isfinite(input_xy).all(axis=1)
    missing_coordinate_count = int((~finite_input).sum())
    frame = frame.loc[finite_input].copy()
    geographic = frame.to_crs("EPSG:4326")
    coords = np.array([(p.x, p.y) for p in geographic.geometry], dtype=float).reshape(-1, 2)
    valid_coords = (
        np.isfinite(coords).all(axis=1)
        & (np.abs(coords[:, 0]) <= 180)
        & (np.abs(coords[:, 1]) <= 90)
    )
    invalid_coordinate_count = int((~valid_coords).sum())
    frame = frame.loc[valid_coords].copy()
    # Duplicate OSM identifiers are resolved by stable first occurrence.
    before = len(frame)
    if "osm_id" in frame.columns:
        has_id = frame["osm_id"].notna()
        duplicate_id = has_id & frame["osm_id"].duplicated(keep="first")
        frame = frame.loc[~duplicate_id].copy()
    id_duplicates = before - len(frame)
    # Geometry duplicates are explicitly detected after reprojection to geographic coordinates.
    frame = frame.to_crs("EPSG:4326")
    before = len(frame)
    duplicate_key_fields = [
        field for field in ("name", "amenity", "shop", "tourism") if field in frame
    ]
    geometry_keys = frame.geometry.apply(lambda geom: geom.wkb_hex).astype(str)
    for field in duplicate_key_fields:
        geometry_keys = geometry_keys + "|" + frame[field].fillna("").astype(str)
    frame = frame.loc[~geometry_keys.duplicated(keep="first")].copy()
    geometry_duplicates = before - len(frame)
    boundary_wgs = boundary.to_crs("EPSG:4326").geometry.union_all()
    in_boundary = frame.geometry.within(boundary_wgs) | frame.geometry.intersects(boundary_wgs)
    outside_count = int((~in_boundary).sum())
    frame = frame.loc[in_boundary].copy()
    frame["longitude_wgs84"] = frame.geometry.x
    frame["latitude_wgs84"] = frame.geometry.y
    if "name" not in frame:
        frame["name"] = pd.NA
    frame["name_missing"] = frame["name"].isna() | frame["name"].astype(str).str.strip().eq("")
    if "category" not in frame:
        frame["category"] = _derive_category(frame, taxonomy)
    frame["category"] = frame["category"].fillna("unclassified").astype(str).str.lower().str.strip()
    frame["source_row"] = frame.index.astype(str)
    report = {
        "raw_count": original_count,
        "valid_count": len(frame),
        "removed_count": original_count - len(frame),
        "duplicate_osm_id_count": int(id_duplicates),
        "duplicate_geometry_count": int(geometry_duplicates),
        "missing_or_nonfinite_coordinate_count": missing_coordinate_count,
        "invalid_coordinate_count": invalid_coordinate_count,
        "empty_geometry_count": empty_geometry_count,
        "invalid_geometry_count": invalid_geometry_count,
        "outside_boundary_count": outside_count,
        "missing_name_count": int(frame["name_missing"].sum()),
        "raw_missingness": raw_missingness,
        "missingness": {str(k): int(v) for k, v in frame.isna().sum().items()},
        "category_counts": {str(k): int(v) for k, v in frame.category.value_counts().items()},
        "analysis_crs": analysis_crs,
        "spatial_bounds_wgs84": [float(v) for v in frame.total_bounds] if len(frame) else [],
        "decisions": [
            "unnamed but spatially valid records retained",
            "duplicate identifiers and exact point geometries retain first input record",
            "non-point features represented by an interior representative point",
            "records outside boundary removed",
            "invalid geometries repaired with Shapely make_valid where possible",
        ],
    }
    frame["source_row"] = frame["source_row"].astype(str)
    return frame.to_crs(analysis_crs), report


def save_quality_report(report: dict[str, Any], path: Path) -> None:
    """Write a stable JSON report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def _find_column(columns: pd.Index, candidates: tuple[str, ...]) -> str:
    mapping = {str(column).lower(): str(column) for column in columns}
    for candidate in candidates:
        if candidate in mapping:
            return mapping[candidate]
    raise ValueError(f"Could not find coordinate column; expected one of {candidates}")


def _derive_category(
    frame: gpd.GeoDataFrame, taxonomy: dict[str, dict[str, list[str]]] | None
) -> pd.Series:
    if taxonomy:
        result = pd.Series("unclassified", index=frame.index, dtype="object")
        for category, tag_groups in taxonomy.items():
            for key, values in tag_groups.items():
                if key in frame:
                    matched = frame[key].astype("string").isin(values) & result.eq("unclassified")
                    result.loc[matched] = category
        return result
    for key in ("amenity", "shop", "tourism", "office", "healthcare"):
        if key in frame:
            return frame[key].where(frame[key].notna(), "unclassified").astype(str)
    return pd.Series("unclassified", index=frame.index)
