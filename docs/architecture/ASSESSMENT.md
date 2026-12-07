# Internal architecture assessment

## Reference study

The GEEMu reference repository separates an entry instruction (`SKILL.md`), focused
references, examples, templates, deterministic environment checks, and run records.
Its workflow verifies the environment, establishes research design and boundary
semantics, explains data transformations, and records each execution. The project
adopts these organizational principles without GEE, geemap, Cloud credentials, or
remote sensing dependencies. GEEMu's examples and reusable knowledge are licensed
separately as described in that repository's notices; none are copied here.

## Proposed boundaries

- `data.acquisition`: network access, cache, and source provenance.
- `preprocessing`: format import, coordinate and geometry validation, auditable cleaning.
- `models`: projected-coordinate clustering, metrics, and model serialization.
- `spatial`: counts and area-normalized grids, independent from clustering.
- `visualization`: static map and metric exports.
- `cli`: orchestration and file locations only.

The default metric analysis CRS is UTM 31N (EPSG:32631), whose zone spans 0–6°E;
Lagos is approximately 2.7–4.0°E. It is therefore a suitable local metric candidate.
Recheck boundary bounds after loading; projected units are asserted before K-Means.
No K is selected by a single internal metric. Coverage and mapped counts are not
equivalent to the true business population.

