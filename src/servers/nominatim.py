from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx


@dataclass
class NominatimServer:
    """Lightweight client for OSM Nominatim operations."""

    base_url: str = "https://nominatim.openstreetmap.org"
    user_agent: str = "ai-agentic-assignment/0.1 (+https://example.com)"
    email: Optional[str] = None
    timeout: float = 10.0
    throttle_seconds: float = 1.0

    def _headers(self) -> Dict[str, str]:
        headers = {"User-Agent": self.user_agent}
        if self.email:
            headers["Accept-Language"] = "en"
            headers["From"] = self.email
        return headers

    def command_schemas(self) -> List[Dict[str, Any]]:
        """Schemas mirroring MCP-style tool metadata."""
        return [
            {
                "name": "nominatim_geocode",
                "description": "Geocode an address string using OSM Nominatim.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Free-form address"},
                        "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 10},
                        "countrycodes": {"type": "string", "description": "ISO country codes, comma separated"},
                        "language": {"type": "string", "description": "Preferred language code"},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "nominatim_reverse",
                "description": "Reverse geocode coordinates to an address.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat": {"type": "number"},
                        "lon": {"type": "number"},
                        "zoom": {"type": "integer", "default": 18, "minimum": 3, "maximum": 20},
                        "language": {"type": "string"},
                    },
                    "required": ["lat", "lon"],
                },
            },
            {
                "name": "nominatim_search_poi",
                "description": "Search for points of interest by text and area.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "lat": {"type": "number"},
                        "lon": {"type": "number"},
                        "radius_m": {"type": "integer", "default": 1000},
                        "bbox": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4},
                        "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 50},
                        "category": {"type": "string", "description": "Optional amenity/tourism tag hint"},
                    },
                    "required": ["query"],
                },
            },
        ]

    async def geocode(self, query: str, limit: int = 5, countrycodes: Optional[str] = None, language: Optional[str] = None) -> Dict[str, Any]:
        params = {"q": query, "format": "jsonv2", "limit": min(limit, 10)}
        if countrycodes:
            params["countrycodes"] = countrycodes
        if language:
            params["accept-language"] = language
        async with httpx.AsyncClient(timeout=self.timeout, headers=self._headers()) as client:
            resp = await client.get(f"{self.base_url}/search", params=params)
            resp.raise_for_status()
            await asyncio.sleep(self.throttle_seconds)
            return resp.json()

    async def reverse(self, lat: float, lon: float, zoom: int = 18, language: Optional[str] = None) -> Dict[str, Any]:
        params = {"lat": lat, "lon": lon, "zoom": zoom, "format": "jsonv2"}
        if language:
            params["accept-language"] = language
        async with httpx.AsyncClient(timeout=self.timeout, headers=self._headers()) as client:
            resp = await client.get(f"{self.base_url}/reverse", params=params)
            resp.raise_for_status()
            await asyncio.sleep(self.throttle_seconds)
            return resp.json()

    async def search_poi(
        self,
        query: str,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        radius_m: int = 1000,
        bbox: Optional[List[float]] = None,
        limit: int = 10,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        params = {"q": query, "format": "jsonv2", "limit": min(limit, 50)}
        if lat is not None and lon is not None:
            params["lat"] = lat
            params["lon"] = lon
            params["radius"] = radius_m
        if bbox:
            params["bounded"] = 1
            params["viewbox"] = ",".join(str(x) for x in bbox)
        if category:
            params["category"] = category
        async with httpx.AsyncClient(timeout=self.timeout, headers=self._headers()) as client:
            resp = await client.get(f"{self.base_url}/search", params=params)
            resp.raise_for_status()
            await asyncio.sleep(self.throttle_seconds)
            return resp.json()

    async def run(self, command: str, **kwargs: Any) -> Any:
        """Dispatch a command name to the underlying method."""
        if command == "nominatim_geocode":
            return await self.geocode(**kwargs)
        if command == "nominatim_reverse":
            return await self.reverse(**kwargs)
        if command == "nominatim_search_poi":
            return await self.search_poi(**kwargs)
        raise ValueError(f"Unknown Nominatim command: {command}")
