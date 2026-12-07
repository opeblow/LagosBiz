"""Validated project configuration loading."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class ProjectConfig:
    """Settings that govern data, model, and output locations."""

    analysis_crs: str = "EPSG:32631"
    random_state: int = 42
    n_init: int = 20
    max_iter: int = 300
    tolerance: float = 0.0001
    k_values: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8, 9, 10)
    silhouette_sample_size: int = 5000
    grid_size_m: int = 1000
    dbscan_eps_m: float = 1000
    dbscan_min_samples: int = 10
    stability_runs: int = 5
    categories: dict[str, dict[str, list[str]]] | None = None


def load_config(path: Path) -> ProjectConfig:
    """Load YAML settings, rejecting unknown keys and invalid ranges."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    allowed = {
        "analysis_crs",
        "random_state",
        "n_init",
        "max_iter",
        "tolerance",
        "k_values",
        "silhouette_sample_size",
        "grid_size_m",
        "dbscan_eps_m",
        "dbscan_min_samples",
        "stability_runs",
        "categories",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"Unknown configuration keys: {', '.join(sorted(unknown))}")
    values = dict(raw)
    if "k_values" in values:
        values["k_values"] = tuple(int(k) for k in values["k_values"])
    config = ProjectConfig(**values)
    if not config.analysis_crs.startswith("EPSG:"):
        raise ValueError("analysis_crs must be an EPSG authority code")
    if any(k < 2 for k in config.k_values):
        raise ValueError("Every candidate K must be at least 2")
    if config.silhouette_sample_size < 2 or config.grid_size_m <= 0:
        raise ValueError("Sample size and grid size must be positive")
    if config.n_init < 1 or config.max_iter < 1 or config.tolerance <= 0:
        raise ValueError("K-Means initialization, iterations, and tolerance must be positive")
    if config.dbscan_eps_m <= 0 or config.dbscan_min_samples < 1 or config.stability_runs < 2:
        raise ValueError("DBSCAN parameters and stability run count are invalid")
    return config
