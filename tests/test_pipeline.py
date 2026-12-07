from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lagos_spatial import cli
from lagos_spatial.models import (
    evaluate_k_range,
    fit_kmeans,
    initialization_stability,
    load_model,
    resampling_stability,
    save_model,
)
from lagos_spatial.preprocessing import clean_businesses, read_businesses
from lagos_spatial.spatial import square_grid_counts
from lagos_spatial.visualization import save_interactive_map


def test_cleaning_retains_unnamed_and_projects(sample_points, boundary):
    clean, report = clean_businesses(sample_points, boundary)
    assert len(clean) == 4
    assert clean.crs.to_epsg() == 32631
    assert report["missing_name_count"] == 1
    assert report["removed_count"] == 0
    np.testing.assert_allclose(clean.longitude_wgs84, [3.0, 3.1, 4.0, 4.1], atol=1e-8)
    np.testing.assert_allclose(
        clean.to_crs("EPSG:4326").geometry.x, clean.longitude_wgs84, atol=1e-6
    )


def test_kmeans_is_deterministic_and_serializable(sample_points, boundary, tmp_path):
    clean, _ = clean_businesses(sample_points, boundary)
    first, labels_a = fit_kmeans(clean, 2, random_state=11)
    second, labels_b = fit_kmeans(clean, 2, random_state=11)
    np.testing.assert_array_equal(labels_a, labels_b)
    assert set(labels_a) <= {0, 1}
    assert first.cluster_centers_.shape == (2, 2)
    stability = initialization_stability(clean, 2, (2, 3, 4))
    assert stability["runs"] == 3
    assert -1 <= stability["pairwise_adjusted_rand_mean"] <= 1
    resampled = resampling_stability(clean, 2, (2, 3, 4), sample_fraction=0.75)
    assert resampled["runs"] == 3
    assert -1 <= resampled["pairwise_adjusted_rand_mean"] <= 1
    path = tmp_path / "model.joblib"
    save_model(first, path, {"seed": 11})
    np.testing.assert_array_equal(
        load_model(path).predict(np.column_stack((clean.geometry.x, clean.geometry.y))), labels_a
    )


def test_rejects_geographic_kmeans(sample_points):
    with pytest.raises(ValueError, match="projected"):
        fit_kmeans(sample_points, 2)


def test_k_range_and_grid(sample_points, boundary):
    clean, _ = clean_businesses(sample_points, boundary)
    scores = evaluate_k_range(clean, (2, 3), silhouette_sample_size=4)
    assert list(scores.columns) == [
        "k",
        "inertia",
        "silhouette",
        "davies_bouldin",
        "calinski_harabasz",
    ]
    assert len(scores) == 2
    grid = square_grid_counts(clean, cell_size_m=10000)
    assert grid.business_count.sum() == len(clean)


def test_csv_import(tmp_path):
    path = tmp_path / "points.csv"
    path.write_text("longitude,latitude,name\n3.0,6.5,Test\n", encoding="utf-8")
    frame = read_businesses(path)
    assert frame.crs.to_epsg() == 4326
    assert frame.geometry.iloc[0].x == 3.0


def test_invalid_k(sample_points, boundary):
    clean, _ = clean_businesses(sample_points, boundary)
    with pytest.raises(ValueError, match="K must"):
        fit_kmeans(clean, len(clean))


def test_empty_input_is_reported(sample_points, boundary):
    empty = sample_points.iloc[:0].copy()
    clean, report = clean_businesses(empty, boundary)
    assert clean.empty
    assert report["raw_count"] == report["valid_count"] == 0


def test_interactive_map_handles_timestamp_tags(sample_points, boundary, tmp_path):
    points = sample_points.copy()
    points["survey:date"] = pd.Timestamp("2025-01-02")
    path = tmp_path / "map.html"
    save_interactive_map(points, boundary, path)
    assert path.exists()
    assert "survey:date" not in path.read_text(encoding="utf-8")


def test_offline_cli_pipeline(sample_points, boundary, tmp_path, monkeypatch):
    """Exercise real file IO and orchestration on explicitly synthetic fixtures."""
    root = tmp_path / "project"
    root.mkdir()
    boundary_path = root / "boundary.gpkg"
    input_path = root / "businesses.geojson"
    boundary.to_file(boundary_path, driver="GPKG")
    sample_points.to_file(input_path, driver="GeoJSON")
    monkeypatch.setattr(cli, "ROOT", root)
    monkeypatch.setattr(cli, "CONFIG", Path(__file__).parents[1] / "configs" / "default.yaml")

    cli.main(["validate-data", "--input", str(input_path), "--boundary", str(boundary_path)])
    cli.main(["evaluate", "--input", str(input_path), "--boundary", str(boundary_path)])
    cli.main(
        [
            "train",
            "--input",
            str(input_path),
            "--boundary",
            str(boundary_path),
            "--k",
            "2",
            "--justification",
            "Synthetic fixture check only.",
        ]
    )
    experiment = next((root / "artifacts/experiments").iterdir())
    assert (experiment / "kmeans.joblib").exists()
    assert (experiment / "clustered.gpkg").exists()
    assert (experiment / "centroids.gpkg").exists()
    assert (experiment / "category_cluster_counts.csv").exists()
    cli.main(["report", "--experiment", str(experiment)])
    cli.main(
        [
            "generate-maps",
            "--input",
            str(experiment / "clustered.gpkg"),
            "--boundary",
            str(experiment / "boundary.gpkg"),
        ]
    )
    map_run = next((root / "artifacts/maps").iterdir())
    assert (map_run / "clusters.png").exists()
    assert (map_run / "density_grid.gpkg").exists()
    assert (map_run / "overview.html").exists()
