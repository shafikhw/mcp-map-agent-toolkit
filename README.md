# Assignment 5 — MCP Map Servers

This project builds three MCP-style map servers (Nominatim, OSRM, Overpass) and wires them into an OpenAI agent via function tools. A Jupyter notebook (`assignment5_notebook.ipynb`) holds the summary, design notes, tests, and results.

## Setup
1) (If needed) install libraries:
   ```bash
   pip install -r requirements.txt
   ```
2) Ensure `OPENAI_API_KEY` is set for agent chats.

## Structure
- `src/servers/`: async clients for Nominatim (geocode/reverse/POI), OSRM (route/table/nearest), Overpass (POI find/count/custom).
- `src/agent.py`: aggregates tool schemas and dispatches commands.
- `scripts/demo_agent.py`: interactive chat loop using OpenAI tools.
- `scripts/quick_checks.py`: lightweight wiring smoke checks.
- `assignment5_notebook.ipynb`: summary, design, tests, notes.

## Usage
- Agent demo (openai-agents):
  ```bash
  PYTHONPATH=. python scripts/demo_agent.py --model gpt-4.1-mini
  ```
- Smoke wiring check (hits network):
  ```bash
  PYTHONPATH=. python scripts/quick_checks.py
  ```
- Notebook examples (recorded runs):
  - Open `assignment5_notebook.ipynb` and run the fixed-prompt cells under “Saved Agent Examples” to capture outputs (geocode, route, POI). Each cell calls the existing scripts via `subprocess`.

## Notes
- Public endpoints (Nominatim/OSRM/Overpass) are rate-limited—keep limits small and include the provided User-Agent (already set in code).
- Tests were removed per latest direction; use the notebook example cells and scripts as validation.
- You can override base URLs in server constructors if you self-host endpoints.