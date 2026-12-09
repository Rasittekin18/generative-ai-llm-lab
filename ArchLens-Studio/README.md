# ArchLens Studio

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Next.js 15](https://img.shields.io/badge/Next.js-15.3-0F172A?style=flat-square&logo=nextdotjs&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?style=flat-square&logo=typescript&logoColor=white)
![React Flow](https://img.shields.io/badge/React_Flow-%40xyflow%2Freact-FF0072?style=flat-square)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4.0-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-Pytest_%2B_Vitest-4F46E5?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-teal?style=flat-square)

**Zero-API-key interactive Codebase Architecture Visualizer and Agentic System Flow Simulator, built with the Vibe Engineering workflow from Ed Donner's AI Coder course.**

</div>

---

## Overview & Core Capabilities

**ArchLens Studio** combines deterministic static codebase analysis with an interactive graph canvas and step-by-step Agentic Engineering simulations — requiring **no external LLM API key** to inspect repositories or simulate agent workflows:

- **Deterministic Local Repository Scanner (`backend/app/analyzer/scanner.py`):**
  - Parses **Python AST** modules, imports, and **FastAPI** endpoints.
  - Scans **JavaScript / TypeScript** imports, **Next.js / React** components, **Docker / docker-compose** services, and agentic configuration structures (`AGENTS.md`, `.claude/`).
- **Interactive Architecture Graph (`@xyflow/react`):**
  - Renders clickable system nodes (`ArchNodeCard`) and dependency edges inside `ArchStudio`, letting you inspect module relationships across any local directory.
- **Path-Traversal-Protected Source Inspector (`InspectorPanel`):**
  - Safely previews up to 400 lines of scanned files via `GET /api/file`, enforcing `target.relative_to(root_dir)` boundary validation.
- **Agentic Engineering Flow Simulator (`backend/app/simulator/scenarios.py`):**
  - Built-in interactive step-by-step simulations covering *Context Stack*, *Ralph Loop*, *MCP vs Skills*, and *Multi-Agent Swarm* patterns.
- **Persistent Scan History & Standalone Desktop Mode:**
  - Stores scan snapshots in local **SQLite** (`backend/app/db.py`) and launches in a standalone Chrome/Edge `--app` window via `ArchLens Studio.vbs` / `ArchLens Studio.bat` with automatic backend lifecycle cleanup.

---

## System Architecture

```mermaid
flowchart LR
    UI["Next.js 15 + React 19 UI\n(React Flow @xyflow/react + InspectorPanel)"] <-->|"REST API"| API["FastAPI Backend\n(backend/app/main.py)"]
    API --> SCAN["Deterministic Scanner\n(Python AST, JS/TS, Docker, AGENTS.md)"]
    API --> SIM["Agentic Flow Simulator\n(Context Stack, Ralph Loop, MCP, Swarm)"]
    API <--> DB[("SQLite History\n(backend/app/db.py)")]
    SCAN --> FS["Local Target Codebase\n(Path-Safe Read)"]
```

---

## FastAPI REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Returns backend health status (`{"status": "ok"}`) |
| `POST` | `/api/scan` | Scans a target local directory (defaults to ArchLens Studio itself) and saves snapshot |
| `GET` | `/api/scans` | Lists recent saved scan summaries from SQLite |
| `GET` | `/api/scans/{scan_id}` | Loads a previously saved full `ScanResult` graph |
| `GET` | `/api/file` | Safely reads source content (up to 400 lines) inside the scanned root directory |
| `GET` | `/api/simulations` | Returns built-in interactive Agentic Engineering simulation scenarios |

---

## Project Structure

```text
ArchLens-Studio/
├── backend/
│   ├── app/
│   │   ├── analyzer/
│   │   │   └── scanner.py       # Python AST, JS/TS, FastAPI, Docker & AGENTS.md scanner
│   │   ├── simulator/
│   │   │   └── scenarios.py     # Built-in Agentic Engineering flow simulation scenarios
│   │   ├── db.py                # SQLite persistence for scan summaries and graphs
│   │   ├── main.py              # FastAPI app, REST endpoints & static bundle serving
│   │   └── models.py            # Pydantic data models
│   ├── tests/
│   │   ├── test_analyzer.py     # Static scanner unit tests
│   │   └── test_api.py          # API & path-safety integration tests
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js 15 App Router entry & global styles
│   │   ├── components/          # ArchStudio, ArchNodeCard, InspectorPanel & tests
│   │   ├── lib/api.ts           # Typed backend API client
│   │   └── types/archlens.ts    # TypeScript domain interfaces
│   ├── next.config.ts
│   ├── package.json
│   └── vitest.config.ts
├── scripts/
│   ├── create_desktop_shortcut.ps1
│   ├── start_windows.ps1 / stop_windows.ps1
│   └── start_mac.sh / stop_mac.sh
├── assets/archlens.ico
├── ArchLens Studio.bat
├── ArchLens Studio.vbs
├── launcher.py
├── Dockerfile
└── docker-compose.yml
```

---

## Quick Start (Desktop App — Double Click)
- Double-click **`ArchLens Studio.vbs`** (silent launch, no console window) or **`ArchLens Studio.bat`** in the project root.
- It automatically starts the local FastAPI backend, opens **ArchLens Studio** in a standalone Chrome/Edge app window (no browser tabs or address bar), and cleanly shuts down the backend when you close the window.
- Optional: Run `.\scripts\create_desktop_shortcut.ps1` to place an **ArchLens Studio** icon shortcut on your Windows Desktop.

## Quick Start (Local CLI)
1. **Backend (`FastAPI`):**
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend (`Next.js` static bundle or dev server):**
   - Production static bundle is served automatically by FastAPI at `http://localhost:8000` after `npm run build` in `frontend/`.
   - Or run `npm run dev` in `frontend/` for hot-reload at `http://localhost:3000`.

## Quick Start (Docker)
- **Windows:** `.\scripts\start_windows.ps1` (stop with `.\scripts\stop_windows.ps1`)
- **macOS/Linux:** `./scripts/start_mac.sh` (stop with `./scripts/stop_mac.sh`)

## Tests
- Backend: `cd backend && .\.venv\Scripts\pytest -v`
- Frontend: `cd frontend && npm test`
