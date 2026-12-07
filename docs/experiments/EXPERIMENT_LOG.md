# Experiment log

## Recorded real-data run

Experiment `20261207T200854Z` used the cached OSM extract retrieved on 2026-12-07
UTC. The raw extract contains 748 mapped features; preprocessing retained all 748,
including 60 unnamed records. The selected K=3 is documented as a preliminary
interpretive compromise, not a uniquely optimal or externally validated solution.
The record reports silhouette 0.586, Davies–Bouldin 0.743, Calinski–Harabasz
576.903, five-seed initialization ARI 1.0, and five-resample ARI mean 0.827
(standard deviation 0.095). These are internal geometry and sensitivity diagnostics.

The input, processed layer, evaluation output, model, clustered and centroid
GeoPackages, density grid, maps, quality report, and experiment metadata are present
locally under `data/` and `artifacts/`. Raw and generated datasets are gitignored, so
the figures and screenshots in the repository document this run but do not embed the
full input. Reproduce a current snapshot with the documented download and CLI steps;
OSM changes over time, so metric values may differ.

Each `train` run writes a unique UTC timestamp folder with a JSON record, model,
clustered GeoPackage, centroid layer, boundary, quality report, cluster map, and DBSCAN
map. The record includes input hashes, configuration, K and its user-supplied
justification, internal scores, seed stability, parameters, software versions, and
output locations. Evaluation runs write companion JSON, CSV, and PNG artifacts. Do
not edit prior records in place; rerun into a new timestamp folder when methods change.

