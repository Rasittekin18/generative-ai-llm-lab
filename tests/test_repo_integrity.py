"""Repository-wide notebook, production Python syntax, and project README integrity tests."""

import ast
import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
IGNORED_TOP_DIRS = {".git", ".github", "tests", "assets", "docs", "__pycache__", ".pytest_cache"}
PRODUCTION_APPS = [
    "ArchLens-Studio",
    "ContextLingo",
    "DeepResearch-AI",
    "LectureMind",
    "ReceiptGuard-AI",
    "RepairCoach-AI",
    "SecondBrain-Assistant",
    "WP-PC-Pilot",
    "n8n-AI-News-Telegram-Agent",
]


def test_all_notebooks_are_valid_json_with_cells():
    """Tüm Jupyter notebook dosyaları geçerli JSON ve en az bir hücre içermelidir."""
    notebooks = [
        p for p in REPO_ROOT.rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts
    ]
    assert len(notebooks) >= 20

    for nb_path in notebooks:
        data = json.loads(nb_path.read_text(encoding="utf-8"))
        assert isinstance(data.get("cells"), list) and len(data["cells"]) > 0, (
            f"Boş veya bozuk notebook: {nb_path}"
        )
        assert "nbformat" in data, f"nbformat eksik: {nb_path}"


def test_production_app_python_files_parse_cleanly():
    """Tüm üretim uygulamalarındaki Python dosyaları geçerli sözdizimine sahip olmalıdır."""
    checked = 0
    for app_name in PRODUCTION_APPS:
        app_dir = REPO_ROOT / app_name
        for py_path in app_dir.rglob("*.py"):
            if any(part in {".venv", "venv", "node_modules", "__pycache__"} for part in py_path.parts):
                continue
            ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
            checked += 1
    assert checked >= 50


def test_every_project_directory_has_readme():
    """Her proje ve modül klasöründe README.md bulunmalıdır."""
    project_dirs = [
        d for d in REPO_ROOT.iterdir() if d.is_dir() and d.name not in IGNORED_TOP_DIRS
    ]
    assert len(project_dirs) >= 15

    missing = [
        d.name
        for d in project_dirs
        if not any(p.name == "README.md" for p in d.iterdir())
    ]
    assert not missing, f"README.md eksik proje klasörleri: {missing}"
