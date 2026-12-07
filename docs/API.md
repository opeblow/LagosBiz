# Command reference

Run commands from the repository root with `uv run lagos-spatial`.

| Command | Purpose |
|---|---|
| `check-environment` | Versions and importability of required/optional libraries |
| `download-data [--boundary PATH]` | Resolve or load boundary, then fetch/cache configured OSM features |
| `validate-data --input PATH [--boundary PATH]` | Import, clean, project, and write quality report |
| `evaluate --input PATH [--boundary PATH]` | Compute candidate-K internal indices and save CSV/PNG/JSON |
| `train --input PATH --k K --justification TEXT [--boundary PATH]` | Fit, compare DBSCAN, record stability, and save GIS artifacts |
| `generate-maps --input PATH --boundary PATH` | Export cluster PNG, density PNG/GPKG, and interactive HTML |
| `report --experiment PATH` | Write a concise summary from a completed experiment folder |

CSV inputs require longitude and latitude column names (aliases `lon`/`lat` and
`x`/`y` are accepted) and are assumed to be EPSG:4326. Vector inputs need a declared
CRS. Live acquisition requires network access; other commands support offline files.

