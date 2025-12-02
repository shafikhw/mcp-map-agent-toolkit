from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Tuple

import httpx


Profile = str
LatLon = Tuple[float, float]  # (lat, lon)


@dataclass
class OsrmServer:
    """Client for OSRM routing utilities."""

    base_url: str = "https://router.project-osrm.org"
    user_agent: str = "ai-agentic-assignment/0.1"
    timeout: float = 15.0

    _valid_profiles = ("driving", "walking", "cycling")

    def command_schemas(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "osrm_route",
                "description": "Compute a route between two coordinates.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "profile": {"type": "string", "enum": list(self._valid_profiles), "default": "driving"},
                        "origin": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                        "destination": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                        "overview": {"type": "string", "enum": ["full", "simplified", "false"], "default": "simplified"},
                        "steps": {"type": "boolean", "default": True},
                    },
                    "required": ["origin", "destination"],
                },
            },
            {
                "name": "osrm_table",
                "description": "Generate distance/duration matrix for coordinates.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "profile": {"type": "string", "enum": list(self._valid_profiles), "default": "driving"},
                        "coords": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}, "minItems": 2},
                        "sources": {"type": "array", "items": {"type": "integer"}, "description": "Indexes to use as sources"},
                        "destinations": {"type": "array", "items": {"type": "integer"}, "description": "Indexes to use as destinations"},
                    },
                    "required": ["coords"],
                },
            },
            {
                "name": "osrm_nearest",
                "description": "Snap a coordinate to the nearest road nodes.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "profile": {"type": "string", "enum": list(self._valid_profiles), "default": "driving"},
                        "coord": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                        "number": {"type": "integer", "default": 1, "minimum": 1, "maximum": 10},
                    },
                    "required": ["coord"],
                },
            },
        ]

    def _validate_profile(self, profile: Profile) -> Profile:
        if profile not in self._valid_profiles:
            raise ValueError(f"Invalid profile {profile}, choose from {self._valid_profiles}")
        return profile

    def _fmt_coord(self, coord: LatLon) -> str:
        lat, lon = coord
        return f"{lon},{lat}"

    def _fmt_coords(self, coords: Iterable[LatLon]) -> str:
        return ";".join(self._fmt_coord(c) for c in coords)

    async def route(
        self,
        profile: Profile,
        origin: LatLon,
        destination: LatLon,
        overview: str = "simplified",
        steps: bool = True,
    ) -> Dict[str, Any]:
        profile = self._validate_profile(profile)
        params = {"overview": overview, "steps": str(steps).lower()}
        url = f"{self.base_url}/route/v1/{profile}/{self._fmt_coords([origin, destination])}"
        async with httpx.AsyncClient(timeout=self.timeout, headers={"User-Agent": self.user_agent}) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()

    async def table(
        self,
        profile: Profile,
        coords: List[LatLon],
        sources: List[int] | None = None,
        destinations: List[int] | None = None,
    ) -> Dict[str, Any]:
        profile = self._validate_profile(profile)
        params: Dict[str, Any] = {}
        if sources:
            params["sources"] = ";".join(str(s) for s in sources)
        if destinations:
            params["destinations"] = ";".join(str(d) for d in destinations)
        url = f"{self.base_url}/table/v1/{profile}/{self._fmt_coords(coords)}"
        async with httpx.AsyncClient(timeout=self.timeout, headers={"User-Agent": self.user_agent}) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()

    async def nearest(self, profile: Profile, coord: LatLon, number: int = 1) -> Dict[str, Any]:
        profile = self._validate_profile(profile)
        params = {"number": number}
        url = f"{self.base_url}/nearest/v1/{profile}/{self._fmt_coord(coord)}"
        async with httpx.AsyncClient(timeout=self.timeout, headers={"User-Agent": self.user_agent}) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()

    async def run(self, command: str, **kwargs: Any) -> Any:
        if command == "osrm_route":
            return await self.route(**kwargs)
        if command == "osrm_table":
            return await self.table(**kwargs)
        if command == "osrm_nearest":
            return await self.nearest(**kwargs)
        raise ValueError(f"Unknown OSRM command: {command}")
