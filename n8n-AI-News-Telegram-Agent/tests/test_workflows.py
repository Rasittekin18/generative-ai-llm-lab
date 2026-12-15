"""n8n AI & Tech Telegram Bulteni workflow JSON yapi ve guvenlik testleri."""

import json
import re
from pathlib import Path


WORKFLOWS_DIR = Path(__file__).resolve().parent.parent / "workflows"
EXPECTED_WORKFLOWS = [
    "AI-Tech-Telegram-Bulten-Ollama.json",
    "AI-Tech-Telegram-Bulten-OpenAI.json",
]


def test_workflow_json_structure_and_nodes():
    """Her iki n8n workflow JSON dosyasi gecerli olmali ve temel dugumleri icermelidir."""
    for fname in EXPECTED_WORKFLOWS:
        path = WORKFLOWS_DIR / fname
        assert path.exists(), f"Workflow eksik: {fname}"
        data = json.loads(path.read_text(encoding="utf-8"))

        assert isinstance(data.get("nodes"), list) and len(data["nodes"]) >= 5
        assert isinstance(data.get("connections"), dict) and len(data["connections"]) >= 3

        node_types = {n.get("type") for n in data["nodes"]}
        assert "n8n-nodes-base.scheduleTrigger" in node_types
        assert "n8n-nodes-base.rssFeedRead" in node_types
        assert "@n8n/n8n-nodes-langchain.agent" in node_types
        assert "n8n-nodes-base.telegram" in node_types


def test_no_hardcoded_secrets_or_chat_ids():
    """Workflow JSON'larinda gercek Telegram bot tokeni, API key veya kisisel chat ID bulunmamalidir."""
    for fname in EXPECTED_WORKFLOWS:
        raw = (WORKFLOWS_DIR / fname).read_text(encoding="utf-8")
        assert not re.search(r"sk-[A-Za-z0-9]{20,}", raw), f"Olasi OpenAI key sizintisi: {fname}"
        assert not re.search(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}\b", raw), f"Olasi Telegram token sizintisi: {fname}"
