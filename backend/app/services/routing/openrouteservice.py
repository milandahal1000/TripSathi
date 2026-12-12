"""OpenRouteService driving estimates, using (longitude, latitude) coordinates."""

import json
from dataclasses import dataclass
from functools import lru_cache
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from math import ceil, floor
from time import monotonic
from typing import Annotated, Literal

from pydantic import BaseModel, Field, SecretStr, ValidationError

from app.core.config import get_settings

Coordinate = tuple[
    Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False, strict=True)],
    Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False, strict=True)],
]
Metric = Annotated[float, Field(ge=0, allow_inf_nan=False, strict=True)]


class RoutingUnavailable(Exception):
    """A provider failure that callers may display without exposing credentials."""


class RouteNotFound(RoutingUnavailable):
    """Only this set of waypoints failed. Other days may still have routes."""


@dataclass(frozen=True)
class Leg:
    minutes: int
    metres: int


class MatrixResponse(BaseModel):
    durations: list[list[Metric | None]]
    distances: list[list[Metric | None]]


class RouteGeometry(BaseModel):
    type: Literal["LineString"]
    coordinates: list[Coordinate] = Field(min_length=2)


class RouteFeature(BaseModel):
    geometry: RouteGeometry


class DirectionsResponse(BaseModel):
    features: list[RouteFeature] = Field(min_length=1, max_length=1)


class OpenRouteService:
    def __init__(self, key: SecretStr | None, *, local: bool = False):
        self.local = local
        self.key = key
        self._cached_matrix = lru_cache(maxsize=32)(self._matrix)
        self._cached_geometry = lru_cache(maxsize=32)(self._geometry)

    def _post(self, path: str, body: dict):
        headers = {"Content-Type": "application/json"}
        if self.local:
            # The Compose service is private. Never forward a hosted key to it.
            connection = HTTPConnection("routing", 8082, timeout=8)
            prefix = "/ors"
        else:
            if not self.key or not self.key.get_secret_value().strip():
                raise RoutingUnavailable(
                    "Driving routes are unavailable. Routing is not configured."
                )
            connection = HTTPSConnection("api.heigit.org", timeout=8)
            prefix = "/openrouteservice"
            headers["Authorization"] = self.key.get_secret_value()
        try:
            connection.request(
                "POST", prefix + path, body=json.dumps(body), headers=headers
            )
            response = connection.getresponse()
            if response.status == 429:
                raise RoutingUnavailable(
                    "Routing request limit reached. Try again later."
                )
            if response.status in (400, 404) and path.startswith("/v2/directions/"):
                raise RouteNotFound("No driving directions for these stops.")
            if response.status != 200:
                raise RoutingUnavailable(
                    "The routing service could not supply a driving route."
                )
            return json.loads(response.read())
        except (OSError, HTTPException, ValueError) as error:
            raise RoutingUnavailable("The routing service is unavailable.") from error
        finally:
            connection.close()

    def matrix(
        self, points: tuple[Coordinate, ...]
    ) -> tuple[tuple[Leg | None, ...], ...]:
        return self._cached_matrix(points, floor(monotonic() / 900))

    def _matrix(
        self, points: tuple[Coordinate, ...], interval: int
    ) -> tuple[tuple[Leg | None, ...], ...]:
        raw = self._post(
            "/v2/matrix/driving-car",
            {
                "locations": points,
                "metrics": ["duration", "distance"],
                "units": "m",
            },
        )
        try:
            data = MatrixResponse.model_validate(raw)
            size = len(points)
            for grid in (data.durations, data.distances):
                if len(grid) != size or any(len(row) != size for row in grid):
                    raise ValueError("Matrix dimensions do not match the request")
            return tuple(
                tuple(
                    Leg(ceil(seconds / 60), ceil(metres))
                    if seconds is not None and metres is not None
                    else None
                    for seconds, metres in zip(times, lengths, strict=True)
                )
                for times, lengths in zip(data.durations, data.distances, strict=True)
            )
        except ValueError as error:
            raise RoutingUnavailable(
                "The routing service returned an invalid matrix."
            ) from error

    def geometry(self, points: tuple[Coordinate, ...]) -> tuple[Coordinate, ...]:
        return self._cached_geometry(points, floor(monotonic() / 900))

    def _geometry(
        self, points: tuple[Coordinate, ...], interval: int
    ) -> tuple[Coordinate, ...]:
        raw = self._post(
            "/v2/directions/driving-car/geojson",
            {
                "coordinates": points,
                "instructions": False,
            },
        )
        try:
            data = DirectionsResponse.model_validate(raw)
            return tuple(data.features[0].geometry.coordinates)
        except ValidationError as error:
            raise RoutingUnavailable(
                "The routing service returned an invalid map route."
            ) from error


@lru_cache
def get_routing_service() -> OpenRouteService:
    settings = get_settings()
    return OpenRouteService(settings.ors_api_key, local=settings.ors_local)
