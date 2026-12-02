# ArchLens Studio — AGENTS.md

## Project Vision
ArchLens Studio is a 100% local, zero-API-key interactive Codebase Architecture Visualizer and System/Agentic Flow Simulator. Users can scan any local project directory to generate a clickable dependency, API, Docker, and `.claude`/agent configuration map, inspect source files and connections, and run step-by-step visual flow simulations (both over scanned projects and built-in Agentic Engineering scenarios).

## Architecture & Stack
- **Frontend (`frontend/`):** Next.js (App Router, TypeScript, Tailwind CSS, `@xyflow/react`, `lucide-react`). Configured with `output: 'export'` so FastAPI can serve the static bundle in production/Docker while supporting `npm run dev` with API proxy/CORS in local development.
- **Backend (`backend/`):** Python 3.11+ FastAPI application (`pyproject.toml`, managed with `uv` in Docker and compatible with `venv`/`pip` locally). Deterministic static analysis using Python `ast`, regex JS/TS import parsing, `Dockerfile`/`docker-compose.yml` parsing, and `.claude`/`AGENTS.md` discovery.
- **Database (`db/`):** Lightweight SQLite (`db/archlens.db`) storing scan history and saved architecture snapshots.
- **Packaging (`Dockerfile`, `scripts/`):** Multi-stage Docker build serving frontend + backend on port `8000`, with Windows PowerShell and macOS/Linux bash start/stop scripts.

## Color Scheme (Dark Studio Theme)
- Canvas Background: `#0d1117`
- Panel Background: `#161b22`
- Accent Yellow: `#ecad0a` (active simulation step, key metrics)
- Blue Primary: `#209dd7` (services, API nodes, links)
- Purple Secondary: `#753991` (primary buttons, agent/loop nodes)
- Dark Navy: `#032147` (header accents)
- Gray Text: `#888888` (supporting labels)

## Coding Standards
1. Keep everything simple and modular. Never over-engineer or add unnecessary defensive checks.
2. Zero external LLM API keys required at runtime. All scanning and simulation logic must be 100% deterministic and local.
3. Never use emojis in code, comments, logs, or UI copy (use clean SVG/Lucide icons in UI).
4. Write concise docstrings and clear function names.
5. Validate every part incrementally with automated tests (`pytest`, `vitest`, `playwright`) before moving on.
