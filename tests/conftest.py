"""Small synthetic geometries for tests only; they are not research observations."""

import geopandas as gpd
import pytest
from shapely.geometry import Point, box


@pytest.fixture
def boundary():
    return gpd.GeoDataFrame(
        {"name": ["synthetic test polygon"]}, geometry=[box(2.5, 6.0, 4.5, 7.0)], crs="EPSG:4326"
    )


@pytest.fixture
def sample_points():
    return gpd.GeoDataFrame(
        {
            "osm_id": ["n1", "n2", "n3", "n4"],
            "category": ["bank"] * 4,
            "name": ["A", None, "B", "C"],
        },
        geometry=[Point(3.0, 6.5), Point(3.1, 6.5), Point(4.0, 6.5), Point(4.1, 6.5)],
        crs="EPSG:4326",
    )
