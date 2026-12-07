# Reproducibility

Use `uv sync --extra dev --extra osm` to install dependencies and retain `uv.lock`.
Record the exact input files, their SHA-256 fingerprints, the boundary source and
retrieval date, the YAML config, Python and scikit-learn versions, candidate K values,
and random seed with each experiment. Experiments receive timestamp-based unique
directories and are not silently overwritten. OSM API calls are excluded from CI.

