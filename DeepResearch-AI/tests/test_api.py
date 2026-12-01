from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_home_endpoints(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "test_history.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    from app.config import get_settings

    get_settings.cache_clear()

    client = TestClient(app)
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "ok"}

    home_res = client.get("/")
    assert home_res.status_code == 200
    assert "DeepResearch AI" in home_res.text
