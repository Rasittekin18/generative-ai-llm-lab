"""FastAPI entry point for ArchLens Studio."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.analyzer.scanner import _detect_language, scan_project
from app.db import get_scan, init_db, list_scans, save_scan
from app.models import FileContentResponse, ScanRequest, ScanResult, ScanSummary, SimulationScenario
from app.simulator.scenarios import get_builtin_scenarios

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
LOCAL_FRONTEND_OUT = PROJECT_ROOT / "frontend" / "out"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="ArchLens Studio API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/scan", response_model=ScanResult)
def create_scan(req: ScanRequest) -> ScanResult:
    """Scan the given local directory path (defaults to ArchLens Studio itself)."""
    target = Path(req.path).expanduser() if req.path and req.path.strip() else PROJECT_ROOT
    try:
        result = scan_project(target)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    save_scan(result)
    return result


@app.get("/api/scans", response_model=list[ScanSummary])
def read_scans() -> list[ScanSummary]:
    """Return recent saved scan summaries."""
    return list_scans()


@app.get("/api/scans/{scan_id}", response_model=ScanResult)
def read_scan(scan_id: str) -> ScanResult:
    """Load a previously saved scan result."""
    result = get_scan(scan_id)
    if not result:
        raise HTTPException(status_code=404, detail="Scan not found")
    return result


@app.get("/api/file", response_model=FileContentResponse)
def read_file_content(
    root: str = Query(..., description="Scanned project root directory"),
    rel_path: str = Query(..., description="Relative file path inside root"),
) -> FileContentResponse:
    """Safely read source content of a scanned file for the Inspector panel."""
    root_dir = Path(root).resolve()
    target = (root_dir / rel_path).resolve()
    try:
        target.relative_to(root_dir)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Path outside scanned root") from exc

    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    content = target.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    clipped = "\n".join(lines[:400])
    return FileContentResponse(
        path=rel_path,
        language=_detect_language(target),
        loc=len(lines),
        content=clipped,
    )


@app.get("/api/simulations", response_model=list[SimulationScenario])
def read_simulations() -> list[SimulationScenario]:
    """Return built-in interactive architecture and agentic simulation scenarios."""
    return get_builtin_scenarios()


def _resolve_static_dir() -> Path | None:
    if STATIC_DIR.exists() and (STATIC_DIR / "index.html").exists():
        return STATIC_DIR
    if LOCAL_FRONTEND_OUT.exists() and (LOCAL_FRONTEND_OUT / "index.html").exists():
        return LOCAL_FRONTEND_OUT
    return None


_active_static = _resolve_static_dir()
if _active_static is not None:
    app.mount("/", StaticFiles(directory=str(_active_static), html=True), name="static")
else:
    @app.get("/")
    def root_placeholder() -> dict[str, str]:
        return {"message": "ArchLens Studio API running. Build frontend or run Next.js dev server."}
