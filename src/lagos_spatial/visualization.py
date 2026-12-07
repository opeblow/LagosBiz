"""Publication-oriented static figures and GIS exports."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from mpl_toolkits.axes_grid1.anchored_artists import AnchoredSizeBar


def save_cluster_map(
    points: gpd.GeoDataFrame,
    boundary: gpd.GeoDataFrame,
    path: Path,
    title: str = "Lagos business-location clusters",
    centroids: gpd.GeoDataFrame | None = None,
    cluster_column: str = "cluster",
) -> None:
    """Export a labelled static cluster map in a suitable projected CRS."""
    path.parent.mkdir(parents=True, exist_ok=True)
    boundary = boundary.to_crs(points.crs)
    fig, ax = plt.subplots(figsize=(12, 5.5), constrained_layout=True)
    boundary.plot(ax=ax, color="#f4f1e8", edgecolor="#3c4858", linewidth=0.8)
    points.plot(
        ax=ax,
        column=cluster_column,
        categorical=True,
        legend=True,
        markersize=5,
        cmap="tab10",
        alpha=0.75,
    )
    if centroids is not None and not centroids.empty:
        cluster_legend = ax.get_legend()
        if cluster_legend is not None:
            ax.add_artist(cluster_legend)
        centroids.plot(
            ax=ax,
            marker="X",
            color="#171717",
            markersize=75,
            edgecolor="white",
            linewidth=0.7,
            zorder=5,
        )
        ax.legend(
            handles=[
                Line2D(
                    [],
                    [],
                    marker="X",
                    linestyle="",
                    color="#171717",
                    markeredgecolor="white",
                    markersize=9,
                    label="K-Means centroid",
                )
            ],
            loc="upper right",
        )
    ax.set(
        title=title,
        xlabel=f"Easting ({points.crs.axis_info[0].unit_name})",
        ylabel=f"Northing ({points.crs.axis_info[1].unit_name})",
    )
    ax.text(
        0.01,
        0.01,
        "Source: OpenStreetMap contributors · CRS: " + points.crs.to_string(),
        transform=ax.transAxes,
        fontsize=8,
    )
    bar_m = max((ax.get_xlim()[1] - ax.get_xlim()[0]) * 0.12, 1000)
    ax.add_artist(
        AnchoredSizeBar(
            ax.transData,
            bar_m,
            f"{bar_m / 1000:g} km",
            "lower right",
            pad=0.4,
            color="black",
            frameon=True,
            size_vertical=bar_m * 0.015,
        )
    )
    ax.annotate(
        "N",
        xy=(0.96, 0.76),
        xytext=(0.96, 0.66),
        xycoords="axes fraction",
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "-|>", "color": "black"},
    )
    ax.grid(alpha=0.2)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_metric_plot(metrics: pd.DataFrame, path: Path) -> None:
    """Plot four internal clustering metrics without auto-selecting K."""
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        ("inertia", "Inertia (lower)", "Elbow"),
        ("silhouette", "Silhouette (higher)", "Silhouette"),
        ("davies_bouldin", "Davies–Bouldin (lower)", "Davies–Bouldin"),
        ("calinski_harabasz", "Calinski–Harabasz (higher)", "Calinski–Harabasz"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), constrained_layout=True)
    for ax, (column, ylabel, title) in zip(axes.flat, columns, strict=True):
        ax.plot(metrics["k"], metrics[column], marker="o", color="#176b87")
        ax.set(xlabel="Number of clusters (K)", ylabel=ylabel, title=title)
        ax.grid(alpha=0.25)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_density_map(grid: gpd.GeoDataFrame, path: Path) -> None:
    """Export a boundary-clipped, area-normalized density choropleth."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(12, 5.5), constrained_layout=True)
    grid.plot(
        ax=ax,
        column="businesses_per_km2",
        cmap="YlOrRd",
        legend=True,
        edgecolor="white",
        linewidth=0.12,
        missing_kwds={"color": "lightgrey"},
    )
    ax.set(
        title="Mapped business density per square kilometre",
        xlabel="Easting (m)",
        ylabel="Northing (m)",
    )
    ax.text(
        0.01,
        0.01,
        "Source: OpenStreetMap contributors · density is mapped representation",
        transform=ax.transAxes,
        fontsize=8,
    )
    ax.grid(alpha=0.15)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_interactive_map(
    points: gpd.GeoDataFrame,
    boundary: gpd.GeoDataFrame,
    path: Path,
    max_features: int = 20000,
    seed: int = 42,
) -> None:
    """Export HTML with embedded features and OSM tiles, sampling if needed."""
    try:
        import folium
    except ImportError as exc:
        raise RuntimeError(
            "Interactive HTML export needs Folium; install with: uv sync --extra maps"
        ) from exc
    path.parent.mkdir(parents=True, exist_ok=True)
    if max_features < 1:
        raise ValueError("max_features must be positive")
    boundary_wgs = boundary.to_crs("EPSG:4326")
    points_wgs = points.to_crs("EPSG:4326")
    if len(points_wgs) > max_features:
        points_wgs = points_wgs.sample(n=max_features, random_state=seed)
    center = boundary_wgs.geometry.union_all().centroid
    fmap = folium.Map(
        location=[center.y, center.x], zoom_start=9, tiles="OpenStreetMap", control_scale=True
    )
    folium.GeoJson(
        boundary_wgs.to_json(),
        name="Lagos study boundary",
        style_function=lambda _feature: {"color": "#25364a", "weight": 2, "fillOpacity": 0.04},
    ).add_to(fmap)
    tooltip_fields = [field for field in ("name", "category", "cluster") if field in points_wgs]
    feature_fields = ["geometry", *tooltip_fields]
    folium.GeoJson(
        points_wgs[feature_fields].to_json(),
        name=f"Mapped businesses ({len(points_wgs):,} displayed)",
        marker=folium.CircleMarker(radius=3, fill=True, fill_opacity=0.75),
        tooltip=folium.GeoJsonTooltip(fields=tooltip_fields) if tooltip_fields else None,
    ).add_to(fmap)
    folium.LayerControl().add_to(fmap)
    fmap.save(str(path))


def export_gis(points: gpd.GeoDataFrame, path: Path) -> None:
    """Export labelled observations as GeoPackage or GeoJSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    driver = "GPKG" if path.suffix.lower() == ".gpkg" else "GeoJSON"
    points.to_file(path, driver=driver)
