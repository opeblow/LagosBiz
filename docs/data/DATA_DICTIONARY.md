# Data dictionary

| Field | Meaning | Source / handling |
|---|---|---|
| `osm_id` | Stable OSM element identifier | Preserved; extracted IDs use `node/`, `way/`, or `relation/` prefix |
| `osm_type` | OSM element type | Preserved where available |
| `name` | OSM business name | May be missing; missing names are not grounds for dropping a valid location |
| `category` | Configured research category | Derived from OSM `amenity`, `shop`, and `tourism` tags |
| `amenity`, `shop`, `tourism` | Original OSM category tags | Preserved when supplied |
| `longitude_wgs84`, `latitude_wgs84` | Processed feature location in EPSG:4326 | Retained alongside projected geometry |
| `source_row` | Original input row index | Trace link to the unmodified raw file |
| `name_missing` | Whether the business name is absent/blank | Preprocessing flag |
| `cluster` | K-Means partition label | Added during training; label numbers have no ordinal meaning |
| `dbscan_cluster` | DBSCAN label (`-1` is noise) | Added during training; parameter-dependent baseline |
| `business_count` | Count of mapped features in grid cell | Derived spatial aggregation |
| `area_km2` | Grid-cell area clipped to study boundary | Derived from projected geometry |
| `businesses_per_km2` | Count divided by clipped cell area | Mapped-feature representation rate |

Not every offline source provides every field. Missing values and source-specific
columns are preserved and summarized in each data-quality report.

