from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

# Ensure repo root is on path for `src.*` imports when run directly.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from src.agent import MapAgentTools


async def main() -> None:
    toolkit = MapAgentTools()

    print("Schemas:")
    for schema in toolkit.command_schemas():
        print("-", schema["name"])

    # Lightweight smoke checks (no network) to show dispatch wiring.
    try:
        await toolkit.run("nominatim_geocode", query="Beirut, Lebanon", limit=1)
    except Exception as e:
        print("nominatim_geocode call (expected to hit network):", type(e).__name__, e)

    try:
        await toolkit.run("osrm_route", profile="driving", origin=(33.8886, 35.4955), destination=(33.9, 35.5))
    except Exception as e:
        print("osrm_route call (expected to hit network):", type(e).__name__, e)

    try:
        await toolkit.run("overpass_find_poi", tags={"amenity": "cafe"}, center=(33.8886, 35.4955))
    except Exception as e:
        print("overpass_find_poi call (expected to hit network):", type(e).__name__, e)


if __name__ == "__main__":
    asyncio.run(main())
