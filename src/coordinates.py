from functools import lru_cache

from pyproj import CRS, Transformer

WGS84 = "EPSG:4326"


@lru_cache(maxsize=8)
def _transformer(crs_from: str, crs_to: str) -> Transformer:
    return Transformer.from_crs(crs_from, crs_to, always_xy=True)


def _crs_key(crs) -> str:
    return CRS.from_user_input(crs).to_string()


def latlon_to_xy(lat, lon, crs) -> tuple[float, float]:
    x, y = _transformer(WGS84, _crs_key(crs)).transform(lon, lat)
    return x, y


def xy_to_latlon(x, y, crs) -> tuple[float, float]:
    lon, lat = _transformer(_crs_key(crs), WGS84).transform(x, y)
    return lat, lon
