from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
import dotenv

dotenv.load_dotenv()

# Allow running from repo root without installing as a package.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from agents import Agent, Runner, function_tool  # type: ignore

from src.agent import MapAgentTools, default_agent_prompt

toolkit = MapAgentTools()


# Nominatim tools
@function_tool(strict_mode=False)
async def nominatim_geocode(
    query: str,
    limit: int = 5,
    countrycodes: Optional[str] = None,
    language: Optional[str] = None,
) -> Any:
    """Geocode an address with OSM Nominatim."""
    return await toolkit.nominatim.geocode(query=query, limit=limit, countrycodes=countrycodes, language=language)


@function_tool(strict_mode=False)
async def nominatim_reverse(
    lat: float,
    lon: float,
    zoom: int = 18,
    language: Optional[str] = None,
) -> Any:
    """Reverse geocode coordinates to an address."""
    return await toolkit.nominatim.reverse(lat=lat, lon=lon, zoom=zoom, language=language)


@function_tool(strict_mode=False)
async def nominatim_search_poi(
    query: str,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    radius_m: int = 1000,
    bbox: Optional[Sequence[float]] = None,
    limit: int = 10,
    category: Optional[str] = None,
) -> Any:
    """Search for POIs with Nominatim by text and area."""
    return await toolkit.nominatim.search_poi(
        query=query,
        lat=lat,
        lon=lon,
        radius_m=radius_m,
        bbox=list(bbox) if bbox else None,
        limit=limit,
        category=category,
    )


# OSRM tools
@function_tool(strict_mode=False)
async def osrm_route(
    profile: str,
    origin: Sequence[float],
    destination: Sequence[float],
    overview: str = "simplified",
    steps: bool = True,
) -> Any:
    """Compute a route between two coordinates using OSRM."""
    return await toolkit.osrm.route(
        profile=profile,
        origin=(origin[0], origin[1]),
        destination=(destination[0], destination[1]),
        overview=overview,
        steps=steps,
    )


@function_tool(strict_mode=False)
async def osrm_table(
    profile: str,
    coords: Sequence[Sequence[float]],
    sources: Optional[Sequence[int]] = None,
    destinations: Optional[Sequence[int]] = None,
) -> Any:
    """Generate distance/duration matrix with OSRM."""
    pairs: List[Tuple[float, float]] = [(c[0], c[1]) for c in coords]
    return await toolkit.osrm.table(
        profile=profile,
        coords=pairs,
        sources=list(sources) if sources else None,
        destinations=list(destinations) if destinations else None,
    )


@function_tool(strict_mode=False)
async def osrm_nearest(
    profile: str,
    coord: Sequence[float],
    number: int = 1,
) -> Any:
    """Snap a coordinate to the nearest road nodes with OSRM."""
    return await toolkit.osrm.nearest(profile=profile, coord=(coord[0], coord[1]), number=number)


# Overpass tools
@function_tool(strict_mode=False)
async def overpass_find_poi(
    tags: Dict[str, str],
    bbox: Optional[Sequence[float]] = None,
    center: Optional[Sequence[float]] = None,
    radius_m: int = 1000,
    limit: int = 50,
) -> Any:
    """Find POIs by tags within a bbox or around a point using Overpass."""
    return await toolkit.overpass.find_poi(
        tags=tags,
        bbox=list(bbox) if bbox else None,
        center=(center[0], center[1]) if center else None,
        radius_m=radius_m,
        limit=limit,
    )


@function_tool(strict_mode=False)
async def overpass_count_poi(
    tags: Dict[str, str],
    bbox: Optional[Sequence[float]] = None,
    center: Optional[Sequence[float]] = None,
    radius_m: int = 1000,
) -> Any:
    """Count POIs matching tags in an area using Overpass."""
    return await toolkit.overpass.count_poi(
        tags=tags,
        bbox=list(bbox) if bbox else None,
        center=(center[0], center[1]) if center else None,
        radius_m=radius_m,
    )


@function_tool(strict_mode=False)
async def overpass_custom_query(
    query: str,
    timeout: int = 25,
    maxsize: int = 0,
) -> Any:
    """Run a raw Overpass QL query (json output)."""
    return await toolkit.overpass.custom_query(query=query, timeout=timeout, maxsize=maxsize)


def build_agent(model: str) -> Agent:
    return Agent(
        name="MapAgent",
        instructions=default_agent_prompt(),
        tools=[
            nominatim_geocode,
            nominatim_reverse,
            nominatim_search_poi,
            osrm_route,
            osrm_table,
            osrm_nearest,
            overpass_find_poi,
            overpass_count_poi,
            overpass_custom_query,
        ],
        model=model,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive chat with map agent tools (openai-agents).")
    parser.add_argument("--model", default="gpt-4.1-mini", help="OpenAI model (e.g., gpt-4.1-mini)")
    args = parser.parse_args()

    agent = build_agent(model=args.model)

    print("Type your message (or 'exit' to quit). Conversations are kept short-term via conversation_id.")
    conversation_id: str | None = None
    previous_response_id: str | None = None

    while True:
        try:
            user_input = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break

        result = Runner.run_sync(
            agent,
            input=user_input,
            conversation_id=conversation_id,
            previous_response_id=previous_response_id,
        )

        print(result.final_output)

        if result.raw_responses:
            previous_response_id = getattr(result.raw_responses[-1], "response_id", None)
            if hasattr(result.raw_responses[-1], "conversation_id"):
                conversation_id = getattr(result.raw_responses[-1], "conversation_id")


if __name__ == "__main__":
    main()
