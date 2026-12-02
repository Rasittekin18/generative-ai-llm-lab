# ArchLens Studio

Zero-API-key interactive **Codebase Architecture Visualizer** and **Agentic System Flow Simulator**, built with the Vibe Engineering workflow from Ed Donner's AI Coder course.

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
