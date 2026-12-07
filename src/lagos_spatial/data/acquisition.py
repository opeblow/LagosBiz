"""OSM data acquisition with caching, retries, and provenance."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import geopandas as gpd
import requests
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

LOGGER = logging.getLogger(__name__)
OVERPASS_ENDPOINTS = (
    "https://ovp.dresel.systems/api-af/interpreter",
    "https://overpass-api.de/api/interpreter",
)
OVERPASS_BASE_URLS = tuple(endpoint.removesuffix("/interpreter") for endpoint in OVERPASS_ENDPOINTS)
USER_AGENT = "lagos-business-spatial-intelligence/0.1.0 (research pipeline)"
LAGOS_BOUNDARY_QUERY = (
    '[out:json][timeout:{timeout}];area["ISO3166-1"="NG"]["admin_level"="2"]->.nigeria;'
    'relation(area.nigeria)["boundary"="administrative"]["admin_level"="4"]'
    '["name"~"^(Lagos|Lagos State)$",i];out geom;'
)


def fetch_lagos_boundary(cache_dir: Path, timeout: int = 90) -> gpd.GeoDataFrame:
    """Fetch Lagos State's OSM administrative relation; cache the raw response."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    raw_path = cache_dir / "lagos_boundary_overpass.json"
    if raw_path.exists():
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
    else:
        query = LAGOS_BOUNDARY_QUERY.format(timeout=timeout)
        payload, source_endpoint = _post_overpass(query, timeout=timeout)
        raw_path.write_text(json.dumps(payload), encoding="utf-8")
        (cache_dir / "lagos_boundary_provenance.json").write_text(
            json.dumps(
                {
                    "source": source_endpoint,
                    "boundary_resolution": "Lagos level-4 administrative relation within Nigeria",
                    "query": query,
                    "retrieved_utc": datetime.now(UTC).isoformat(),
                    "license": "Open Database License (ODbL)",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    elements = [
        element
        for element in payload.get("elements", [])
        if element.get("type") == "relation"
        and element.get("tags", {}).get("name", "").lower() in {"lagos", "lagos state"}
    ]
    if not elements:
        raise RuntimeError(
            "Overpass found no Lagos State level-4 administrative relation. "
            "Import a boundary GeoJSON/GPKG with --boundary instead."
        )
    from shapely.geometry import MultiPolygon

    outer_lines = []
    for member in elements[0].get("members", []):
        if member.get("role") in ("outer", "") and member.get("geometry"):
            ring = [(p["lon"], p["lat"]) for p in member["geometry"]]
            if len(ring) >= 2:
                outer_lines.append(LineString(ring))
    polygons = list(polygonize(unary_union(outer_lines))) if outer_lines else []
    if not polygons:
        raise RuntimeError(
            "Lagos relation geometry was empty; import a boundary GeoJSON/GPKG instead"
        )
    geom = MultiPolygon(polygons) if len(polygons) > 1 else polygons[0]
    relation = elements[0]
    return gpd.GeoDataFrame(
        [
            {
                "source": "OpenStreetMap",
                "osm_id": relation["id"],
                "name": relation["tags"]["name"],
                "admin_level": relation["tags"].get("admin_level"),
            }
        ],
        geometry=[geom],
        crs="EPSG:4326",
    )


def fetch_osm_businesses(
    boundary: gpd.GeoDataFrame,
    tags: dict[str, list[str]],
    cache_dir: Path,
    timeout: int = 180,
    retries: int = 4,
) -> gpd.GeoDataFrame:
    """Fetch tagged businesses inside boundary using OSMnx when available."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    polygon = boundary.to_crs("EPSG:4326").geometry.union_all()
    cache_key = json.dumps(tags, sort_keys=True).encode() + polygon.wkb
    fingerprint = hashlib.sha256(cache_key).hexdigest()[:12]
    cached = cache_dir / f"osm_businesses_{fingerprint}.geojson"
    if cached.exists():
        return gpd.read_file(cached)
    try:
        import osmnx as ox
    except ImportError as exc:
        raise RuntimeError(
            "OSM extraction needs optional dependency OSMnx. Install with: "
            "uv sync --extra osm. Offline imports remain available."
        ) from exc
    ox.settings.requests_timeout = timeout
    ox.settings.http_user_agent = USER_AGENT
    result = None
    for attempt in range(retries):
        try:
            ox.settings.overpass_url = OVERPASS_BASE_URLS[attempt % len(OVERPASS_BASE_URLS)]
            result = ox.features_from_polygon(
                polygon, cast(dict[str, bool | str | list[str]], tags)
            )
            break
        except Exception as exc:  # network errors vary by backend and OSMnx version
            if attempt + 1 == retries:
                raise RuntimeError(
                    f"OSM extraction failed after {retries} attempts: {exc}. "
                    "Import GeoJSON, GPKG, or CSV offline."
                ) from exc
            delay = min(2**attempt, 30)
            LOGGER.warning("OSM request failed (%s); retrying in %ss", exc, delay)
            time.sleep(delay)
    if result is None or result.empty:
        raise RuntimeError(
            "OSM query returned no features; check tags or import an offline dataset"
        )
    result = result.reset_index()
    if "element" in result.columns and "id" in result.columns:
        result["osm_type"] = result["element"].astype(str)
        result["osm_id"] = result["osm_type"] + "/" + result["id"].astype(str)
    result.to_file(cached, driver="GeoJSON")
    raw_hash = hashlib.sha256(cached.read_bytes()).hexdigest()
    (cache_dir / f"osm_businesses_{fingerprint}.json").write_text(
        json.dumps(
            {
                "tags": tags,
                "retrieved_utc": datetime.now(UTC).isoformat(),
                "source": "OpenStreetMap via OSMnx/Overpass",
                "overpass_endpoint": ox.settings.overpass_url,
                "features": len(result),
                "sha256_geojson": raw_hash,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return result


def _post_overpass(query: str, timeout: int) -> tuple[dict[str, Any], str]:
    for attempt in range(4):
        endpoint = OVERPASS_ENDPOINTS[attempt % len(OVERPASS_ENDPOINTS)]
        try:
            response = requests.post(
                endpoint,
                data={"data": query},
                timeout=timeout,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            return cast(dict[str, Any], response.json()), endpoint
        except (requests.RequestException, ValueError) as exc:
            if attempt == 3:
                raise RuntimeError(f"Overpass boundary request failed: {exc}") from exc
            time.sleep(min(2**attempt, 30))
    raise AssertionError("unreachable")
