"""Spatial density summaries independent of the clustering model."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
from shapely.geometry import box


def square_grid_counts(
    points: gpd.GeoDataFrame,
    cell_size_m: int = 1000,
    boundary: gpd.GeoDataFrame | None = None,
) -> gpd.GeoDataFrame:
    """Aggregate point counts to an aligned square metric grid."""
    if points.crs is None or not points.crs.is_projected:
        raise ValueError("Grid aggregation requires a projected CRS")
    if cell_size_m < 1:
        raise ValueError("cell_size_m must be a positive integer")
    if points.empty:
        raise ValueError("Cannot aggregate an empty point dataset")
    minx, miny, maxx, maxy = points.total_bounds
    x0, y0 = (minx // cell_size_m) * cell_size_m, (miny // cell_size_m) * cell_size_m
    cells = []
    ix = 0
    while x0 + ix * cell_size_m <= maxx:
        iy = 0
        while y0 + iy * cell_size_m <= maxy:
            cells.append(
                box(
                    x0 + ix * cell_size_m,
                    y0 + iy * cell_size_m,
                    x0 + (ix + 1) * cell_size_m,
                    y0 + (iy + 1) * cell_size_m,
                )
            )
            iy += 1
        ix += 1
    grid = gpd.GeoDataFrame({"cell_id": range(len(cells))}, geometry=cells, crs=points.crs)
    if boundary is not None:
        clip_geometry = boundary.to_crs(points.crs).geometry.union_all()
        grid.geometry = grid.geometry.intersection(clip_geometry)
        grid = (
            grid.loc[~grid.geometry.is_empty & (grid.geometry.area > 0)]
            .copy()
            .reset_index(drop=True)
        )
    point_frame = points[["geometry"]].reset_index(drop=True)
    point_frame["_point_id"] = range(len(point_frame))
    joined = gpd.sjoin(point_frame, grid, how="inner", predicate="intersects")
    # Points on a cell edge can intersect multiple cells. Assign them once to the
    # lowest stable cell ID so no valid observation is lost or double-counted.
    joined = joined.sort_values("cell_id").drop_duplicates(subset="_point_id", keep="first")
    counts = joined.groupby("index_right").size()
    grid["business_count"] = grid.index.map(counts).fillna(0).astype(int)
    grid["area_km2"] = grid.geometry.area / 1_000_000
    grid["businesses_per_km2"] = grid["business_count"] / grid["area_km2"]
    return grid


def category_counts(points: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return counts by category and fitted cluster when labels exist."""
    grouping = ["category"] + (["cluster"] if "cluster" in points else [])
    return points.groupby(grouping, dropna=False).size().rename("business_count").reset_index()
