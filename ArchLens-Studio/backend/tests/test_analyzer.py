"""Unit tests for the deterministic static analyzer."""

from pathlib import Path
from app.analyzer.scanner import scan_project


def test_scan_sample_project(tmp_path: Path) -> None:
    # Create a miniature full-stack + agentic repo
    (tmp_path / "AGENTS.md").write_text("# Agents\nKeep it simple.\n", encoding="utf-8")
    (tmp_path / "Dockerfile").write_text("FROM python:3.12-slim\nEXPOSE 8000\n", encoding="utf-8")
    (tmp_path / "docker-compose.yml").write_text(
        "services:\n  web:\n    build: .\n    ports:\n      - '8000:8000'\n",
        encoding="utf-8",
    )
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / "db.py").write_text("import sqlite3\ndef get_conn(): pass\n", encoding="utf-8")
    (tmp_path / "backend" / "main.py").write_text(
        "from fastapi import FastAPI\nfrom backend import db\napp = FastAPI()\n@app.get('/api/items')\ndef items(): return []\n",
        encoding="utf-8",
    )
    (tmp_path / "frontend" / "src").mkdir(parents=True)
    (tmp_path / "frontend" / "src" / "App.tsx").write_text(
        "import React from 'react';\nexport function App() { fetch('/api/items'); return <div />; }\n",
        encoding="utf-8",
    )

    result = scan_project(tmp_path)

    assert result.project_name == tmp_path.name
    assert result.metrics.total_files == 6
    assert result.metrics.endpoints_count == 1
    assert result.metrics.agentic_files_count == 1
    assert result.metrics.docker_services_count == 1
    assert "FastAPI" in result.detected_stack
    assert "Docker" in result.detected_stack

    edge_relations = {(e.source, e.target, e.relation) for e in result.edges}
    assert ("node::backend/main.py", "node::backend/db.py", "persists") in edge_relations
    assert ("node::frontend/src/App.tsx", "node::backend/main.py", "calls") in edge_relations
    assert result.dynamic_flow is not None
    assert len(result.dynamic_flow.steps) >= 3
