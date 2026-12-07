"""K-Means fitting, evaluation, and serialization."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import geopandas as gpd
import numpy as np
import pandas as pd
from joblib import dump, load
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)


def fit_kmeans(
    points: gpd.GeoDataFrame,
    k: int,
    random_state: int = 42,
    n_init: int = 20,
    max_iter: int = 300,
    tol: float = 1e-4,
) -> tuple[KMeans, np.ndarray]:
    """Fit ordinary Euclidean K-Means to projected metric point coordinates."""
    if k < 2 or k >= len(points):
        raise ValueError("K must be >=2 and strictly less than the observation count")
    if n_init < 1 or max_iter < 1 or tol <= 0:
        raise ValueError("n_init, max_iter, and tolerance must be positive")
    xy = _metric_coordinates(points)
    model = KMeans(
        n_clusters=k,
        init="k-means++",
        n_init=n_init,
        max_iter=max_iter,
        tol=tol,
        random_state=random_state,
        algorithm="lloyd",
    )
    labels = model.fit_predict(xy)
    return model, labels


def evaluate_k_range(
    points: gpd.GeoDataFrame,
    k_values: tuple[int, ...],
    seed: int = 42,
    silhouette_sample_size: int = 5000,
    n_init: int = 20,
) -> pd.DataFrame:
    """Compute internal metrics over K candidates; sampled silhouette is seeded."""
    xy = _metric_coordinates(points)
    rows = []
    for k in k_values:
        if k < 2 or k >= len(xy):
            continue
        model = KMeans(
            n_clusters=k, init="k-means++", n_init=n_init, random_state=seed, algorithm="lloyd"
        ).fit(xy)
        labels = model.labels_
        label_count = len(np.unique(labels))
        if 2 <= label_count < len(xy):
            silhouette = silhouette_score(
                xy, labels, sample_size=min(silhouette_sample_size, len(xy)), random_state=seed
            )
            db_index = float(davies_bouldin_score(xy, labels))
            ch_index = float(calinski_harabasz_score(xy, labels))
        else:
            silhouette = db_index = ch_index = float("nan")
        rows.append(
            {
                "k": k,
                "inertia": float(model.inertia_),
                "silhouette": float(silhouette),
                "davies_bouldin": db_index,
                "calinski_harabasz": ch_index,
            }
        )
    return pd.DataFrame(rows)


def evaluate_partition(
    points: gpd.GeoDataFrame,
    labels: np.ndarray,
    inertia: float,
    seed: int = 42,
    silhouette_sample_size: int = 5000,
) -> dict[str, float | int | None]:
    """Evaluate an already-fitted partition without fitting a second estimator."""
    xy = _metric_coordinates(points)
    label_count = len(np.unique(labels))
    result: dict[str, float | int | None] = {
        "observations": len(xy),
        "clusters": label_count,
        "inertia": float(inertia),
        "silhouette": None,
        "davies_bouldin": None,
        "calinski_harabasz": None,
        "silhouette_sample_size": min(silhouette_sample_size, len(xy)),
        "silhouette_random_state": seed,
    }
    if 2 <= label_count < len(xy):
        result["silhouette"] = float(
            silhouette_score(
                xy,
                labels,
                sample_size=min(silhouette_sample_size, len(xy)),
                random_state=seed,
            )
        )
        result["davies_bouldin"] = float(davies_bouldin_score(xy, labels))
        result["calinski_harabasz"] = float(calinski_harabasz_score(xy, labels))
    return result


def fit_dbscan(points: gpd.GeoDataFrame, eps_m: float = 1000, min_samples: int = 10) -> np.ndarray:
    """Density clustering baseline in projected metres; noise uses label -1."""
    if eps_m <= 0 or min_samples < 1:
        raise ValueError("DBSCAN eps_m and min_samples must be positive")
    xy = _metric_coordinates(points)
    labels = DBSCAN(eps=eps_m, min_samples=min_samples, algorithm="kd_tree").fit_predict(xy)
    return cast(np.ndarray, labels)


def initialization_stability(
    points: gpd.GeoDataFrame, k: int, seeds: tuple[int, ...]
) -> dict[str, float | int]:
    """Compare full-data partitions across independent K-Means random seeds."""
    if len(seeds) < 2:
        raise ValueError("At least two random seeds are required for a stability estimate")
    partitions = [fit_kmeans(points, k, random_state=seed)[1] for seed in seeds]
    pair_scores = [
        adjusted_rand_score(partitions[i], partitions[j])
        for i in range(len(partitions))
        for j in range(i + 1, len(partitions))
    ]
    return {
        "runs": len(seeds),
        "pairwise_adjusted_rand_mean": float(np.mean(pair_scores)),
        "pairwise_adjusted_rand_std": float(np.std(pair_scores)),
    }


def resampling_stability(
    points: gpd.GeoDataFrame,
    k: int,
    seeds: tuple[int, ...],
    sample_fraction: float = 0.8,
) -> dict[str, float | int]:
    """Compare partitions predicted over all points from repeated seeded subsamples."""
    if len(seeds) < 2:
        raise ValueError("At least two random seeds are required for a stability estimate")
    if not 0 < sample_fraction < 1:
        raise ValueError("sample_fraction must be between zero and one")
    sample_size = int(len(points) * sample_fraction)
    if sample_size <= k:
        raise ValueError("The resample must contain more observations than K")
    full_xy = _metric_coordinates(points)
    partitions = []
    for seed in seeds:
        sample = points.sample(n=sample_size, random_state=seed)
        model, _ = fit_kmeans(sample, k, random_state=seed)
        partitions.append(model.predict(full_xy))
    pair_scores = [
        adjusted_rand_score(partitions[i], partitions[j])
        for i in range(len(partitions))
        for j in range(i + 1, len(partitions))
    ]
    return {
        "runs": len(seeds),
        "sample_fraction": sample_fraction,
        "pairwise_adjusted_rand_mean": float(np.mean(pair_scores)),
        "pairwise_adjusted_rand_std": float(np.std(pair_scores)),
    }


def save_model(model: KMeans, path: Path, metadata: dict[str, Any]) -> None:
    """Persist estimator and adjacent JSON metadata."""
    path.parent.mkdir(parents=True, exist_ok=True)
    dump(model, path)
    path.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def load_model(path: Path) -> KMeans:
    """Load a trusted local model artifact."""
    model = load(path)
    if not isinstance(model, KMeans):
        raise TypeError("Artifact is not a scikit-learn KMeans model")
    return model


def _metric_coordinates(points: gpd.GeoDataFrame) -> np.ndarray:
    if points.crs is None or not points.crs.is_projected:
        raise ValueError("Distance-based clustering requires a projected CRS in metres")
    if not all(axis.unit_name == "metre" for axis in points.crs.axis_info[:2]):
        raise ValueError("Analysis CRS axes must use metres")
    xy = np.column_stack((points.geometry.x.to_numpy(), points.geometry.y.to_numpy()))
    if not np.isfinite(xy).all():
        raise ValueError("Projected coordinates must be finite")
    return xy
