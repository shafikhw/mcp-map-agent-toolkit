from __future__ import annotations

from typing import Any, Dict, List

from src.servers.nominatim import NominatimServer
from src.servers.osrm import OsrmServer
from src.servers.overpass import OverpassServer


class MapAgentTools:
    """Aggregates map servers and exposes command schemas for agent wiring."""

    def __init__(self) -> None:
        self.nominatim = NominatimServer()
        self.osrm = OsrmServer()
        self.overpass = OverpassServer()

        # Map command name to the backing server instance.
        self._dispatch = {
            "nominatim_geocode": self.nominatim,
            "nominatim_reverse": self.nominatim,
            "nominatim_search_poi": self.nominatim,
            "osrm_route": self.osrm,
            "osrm_table": self.osrm,
            "osrm_nearest": self.osrm,
            "overpass_find_poi": self.overpass,
            "overpass_count_poi": self.overpass,
            "overpass_custom_query": self.overpass,
        }

    def command_schemas(self) -> List[Dict[str, Any]]:
        schemas: List[Dict[str, Any]] = []
        schemas.extend(self.nominatim.command_schemas())
        schemas.extend(self.osrm.command_schemas())
        schemas.extend(self.overpass.command_schemas())
        return schemas

    async def run(self, command: str, **kwargs: Any) -> Any:
        server = self._dispatch.get(command)
        if not server:
            raise ValueError(f"Unknown command: {command}")
        return await server.run(command, **kwargs)


def default_agent_prompt() -> str:
    return (
        "You are a map assistant. Use the provided tools for geocoding, reverse geocoding, "
        "routing, and OSM feature search. Prefer precise coordinates and small limits to "
        "respect rate limits."
    )
