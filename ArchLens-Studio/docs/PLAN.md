# ArchLens Studio — Implementation Plan (`PLAN.md`)

## Part 1: Project Docs & Scaffolding
- [x] Create `AGENTS.md`, `docs/PLAN.md`, `.gitignore`
- [x] Initialize `backend/` FastAPI structure (`pyproject.toml`, `app/main.py`, `app/models.py`, `app/db.py`, `app/analyzer/`)
- [x] Initialize `frontend/` Next.js TypeScript + Tailwind + `@xyflow/react` project

## Part 2: Deterministic Static Analyzer Engine (`backend/app/analyzer/`)
- [x] Directory walker ignoring `.git`, `node_modules`, `.venv`, `__pycache__`, `.next`, `dist`, `build`
- [x] Python AST parser: imports, FastAPI routes (`@app.*`, `@router.*`), classes/functions, LOC
- [x] JS/TS parser: ES imports / dynamic imports, Next.js pages & API routes, LOC
- [x] Infra & Agentic config detector: `Dockerfile`, `docker-compose.yml` services/ports, `package.json`, `pyproject.toml`, `AGENTS.md`
- [x] Graph builder: layered coordinates, nodes (`frontend`, `backend`, `infra`, `agentic`, `database`, `config`), directed edges (`imports`, `calls`, `persists`), file preview endpoint
- [x] SQLite scan history (`GET /api/scans`, `POST /api/scan`, `GET /api/file`, `GET /api/simulations`)
- [x] `pytest` unit & API integration tests

## Part 3: Built-in Agentic & System Flow Simulator Engine
- [x] Pre-built interactive simulation scenarios (`agent-context-loop`, `ralph-hook-loop`, `mcp-vs-skills`, `multi-agent-swarm`)
- [x] Dynamic Request Flow generator for any scanned codebase (`dynamic_flow`)

## Part 4: Next.js Interactive Visualizer & Simulator Frontend (`frontend/`)
- [x] Studio top bar: Mode Switcher (`Codebase Explorer` | `Flow Simulator`), local path input, Self-Scan & Scan History
- [x] React Flow interactive canvas with custom styled nodes by layer, animated edges during simulation, minimap, zoom/fit controls, layer filter chips
- [x] Right Inspector drawer (Node dependencies + source preview in Explorer mode; Play/Step/Speed/Telemetry in Simulator mode)
- [x] `vitest` component tests

## Part 5: Docker Packaging, Scripts & Verification
- [x] Multi-stage `Dockerfile` (Node 20 build -> Python 3.12 + `uv` runtime on port `8000`) and `docker-compose.yml`
- [x] `scripts/start_windows.ps1`, `scripts/stop_windows.ps1`, `scripts/start_mac.sh`, `scripts/stop_mac.sh`
- [x] Full backend `pytest`, frontend `vitest`, `next build` static export, and live FastAPI static-bundle verification
