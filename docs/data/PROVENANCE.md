# Dataset provenance and licensing

The default acquisition path resolves a Lagos/Lagos State level-4 administrative
relation within Nigeria using the Overpass API, then queries tagged features clipped
to that geometry. The resolved OSM relation ID is saved in boundary metadata rather
than assumed in source code. Each successful response is cached with a UTC retrieval
timestamp and query metadata.
The Africa-wide Dresel instance is tried before the FOSSGIS global instance; it uses
daily Geofabrik Africa extracts, while the global fallback may reflect newer edits.
The actual endpoint and retrieval timestamp are retained in provenance.
Administrative boundaries are vector community-map products without a single nominal
cartographic scale; geometric detail varies by place and OSM editing history. Record
retrieval time as the boundary vintage and retain its raw Overpass response.
OSM is continuously edited, so the extraction date identifies a changing snapshot;
Overpass does not provide a stable archival snapshot by itself. For archival studies,
retain the raw response and its hash or use a dated OSM regional extract. The software
stores query text, retrieval time, resolved boundary relation, and a SHA-256 hash for
the downloaded feature GeoJSON.

OSM data is available under the Open Database License (ODbL). Attribute
“© OpenStreetMap contributors” and review ODbL share-alike obligations for database
redistribution. Project source code is MIT licensed; this does not relicense OSM data.
Administrative geometry from OSM is community mapped and is not a surveyed or
official government boundary. For an authoritative administrative analysis, supply
a suitably licensed official boundary as GeoPackage or GeoJSON and record its source,
version, date, scale, and license here before interpreting results.

Offline import accepts GeoJSON, GeoPackage, and CSV with longitude/latitude columns.
Use `validate-data --input PATH --boundary PATH`; CSV coordinates are interpreted as
WGS84. Data are not fabricated when services are unavailable.

