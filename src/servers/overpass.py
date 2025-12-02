from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import httpx


LatLon = Tuple[float, float]  # (lat, lon)
BBox = Sequence[float]  # south, west, north, east


@dataclass
class OverpassServer:
    """Client for Overpass API to query OSM features."""

    base_url: str = "https://overpass-api.de/api/interpreter"
    user_agent: str = "ai-agentic-assignment/0.1"
    timeout: float = 25.0
    max_elements: int = 500

    def command_schemas(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "overpass_find_poi",
                "description": "Find POIs by tags within a bbox or around a point.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tags": {"type": "object", "description": "Key/value tag filters, e.g., {'amenity': 'cafe'}"},
                        "bbox": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4, "description": "south,west,north,east"},
                        "center": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2, "description": "lat, lon"},
                        "radius_m": {"type": "integer", "default": 1000},
                        "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 500},
                    },
                    "required": ["tags"],
                },
            },
            {
                "name": "overpass_count_poi",
                "description": "Count POIs matching tags in an area.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tags": {"type": "object"},
                        "bbox": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4},
                        "center": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                        "radius_m": {"type": "integer", "default": 1000},
                    },
                    "required": ["tags"],
                },
            },
            {
                "name": "overpass_custom_query",
                "description": "Run a raw Overpass QL query (json output).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "timeout": {"type": "integer", "default": 25},
                        "maxsize": {"type": "integer", "default": 0, "description": "Max bytes; 0 uses server default"},
                    },
                    "required": ["query"],
                },
            },
        ]

    def _format_tags(self, tags: Dict[str, str]) -> str:
        return "".join(f'[{k}="{v}"]' for k, v in tags.items())

    async def _post_query(self, query: str) -> Dict[str, Any]:
        headers = {"User-Agent": self.user_agent, "Content-Type": "application/x-www-form-urlencoded"}
        data = {"data": query}
        async with httpx.AsyncClient(timeout=self.timeout, headers=headers) as client:
            resp = await client.post(self.base_url, data=data)
            resp.raise_for_status()
            return resp.json()

    def _area_clause(self, bbox: Optional[BBox], center: Optional[LatLon], radius_m: int) -> str:
        if bbox:
            south, west, north, east = bbox
            return f"({south},{west},{north},{east})"
        if center:
            lat, lon = center
            return f"(around:{radius_m},{lat},{lon})"
        raise ValueError("bbox or center must be provided")

    async def find_poi(
        self,
        tags: Dict[str, str],
        bbox: Optional[BBox] = None,
        center: Optional[LatLon] = None,
        radius_m: int = 1000,
        limit: int = 50,
    ) -> Dict[str, Any]:
        area_clause = self._area_clause(bbox, center, radius_m)
        filters = self._format_tags(tags)
        limit = max(1, min(limit, self.max_elements))
        query = f"""
        [out:json][timeout:{int(self.timeout)}][maxsize:0];
        (
          node{filters}{area_clause};
          way{filters}{area_clause};
          relation{filters}{area_clause};
        );
        out center {limit};
        """
        return await self._post_query(query)

    async def count_poi(
        self,
        tags: Dict[str, str],
        bbox: Optional[BBox] = None,
        center: Optional[LatLon] = None,
        radius_m: int = 1000,
    ) -> Dict[str, Any]:
        area_clause = self._area_clause(bbox, center, radius_m)
        filters = self._format_tags(tags)
        query = f"""
        [out:json][timeout:{int(self.timeout)}][maxsize:0];
        (
          node{filters}{area_clause};
          way{filters}{area_clause};
          relation{filters}{area_clause};
        );
        out count;
        """
        return await self._post_query(query)

    async def custom_query(self, query: str, timeout: int = 25, maxsize: int = 0) -> Dict[str, Any]:
        if "[out:" not in query:
            query = f"[out:json][timeout:{timeout}][maxsize:{maxsize}];{query}"
        return await self._post_query(query)

    async def run(self, command: str, **kwargs: Any) -> Any:
        if command == "overpass_find_poi":
            return await self.find_poi(**kwargs)
        if command == "overpass_count_poi":
            return await self.count_poi(**kwargs)
        if command == "overpass_custom_query":
            return await self.custom_query(**kwargs)
        raise ValueError(f"Unknown Overpass command: {command}")
