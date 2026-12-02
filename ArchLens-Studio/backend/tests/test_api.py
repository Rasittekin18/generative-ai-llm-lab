"""API integration tests for ArchLens Studio backend."""

from pathlib import Path
from fastapi.testclient import TestClient

import app.db as db_module
from app.main import app


def test_health_scan_history_and_file_preview(tmp_path: Path, monkeypatch) -> None:
    test_db = tmp_path / "test_archlens.db"
    monkeypatch.setattr(db_module, "DEFAULT_DB_PATH", test_db)

    client = TestClient(app)

    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.json() == {"status": "ok"}

    # Self-scan ArchLens Studio
    res_scan = client.post("/api/scan", json={})
    assert res_scan.status_code == 200
    scan_data = res_scan.json()
    assert scan_data["metrics"]["total_files"] >= 4
    assert len(scan_data["nodes"]) >= 4

    # Check history persistence
    res_list = client.get("/api/scans")
    assert res_list.status_code == 200
    assert any(s["scan_id"] == scan_data["scan_id"] for s in res_list.json())

    res_get = client.get(f"/api/scans/{scan_data['scan_id']}")
    assert res_get.status_code == 200
    assert res_get.json()["project_name"] == scan_data["project_name"]

    # File preview works inside root and rejects traversal
    res_file = client.get("/api/file", params={"root": scan_data["root_path"], "rel_path": "AGENTS.md"})
    assert res_file.status_code == 200
    assert "ArchLens Studio" in res_file.json()["content"]

    res_escape = client.get("/api/file", params={"root": scan_data["root_path"], "rel_path": "../kursözeti.md"})
    assert res_escape.status_code == 403

    # Simulations endpoint
    res_sim = client.get("/api/simulations")
    assert res_sim.status_code == 200
    sims = res_sim.json()
    assert len(sims) == 4
    assert {s["id"] for s in sims} == {
        "agent-context-loop",
        "ralph-hook-loop",
        "mcp-vs-skills",
        "multi-agent-swarm",
    }
