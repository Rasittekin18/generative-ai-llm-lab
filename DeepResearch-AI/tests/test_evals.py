"""AI Evaluation tests verifying citation grounding and scoring invariants."""

import asyncio

from app.agents.orchestrator import ResearchOrchestrator
from tests.test_orchestrator import MockFetcher, MockLLMProvider, MockSearcher


def test_eval_all_items_have_valid_citations_and_scores() -> None:
    orchestrator = ResearchOrchestrator(
        llm=MockLLMProvider(),
        searcher=MockSearcher(),  # type: ignore[arg-type]
        fetcher=MockFetcher(),  # type: ignore[arg-type]
    )

    async def _collect() -> list[dict]:
        return [event async for event in orchestrator.run_stream("35000 TL sessiz laptop")]

    events = asyncio.run(_collect())
    final_report = events[-1]["data"]

    allowed_urls = {"https://example.com/model-x"}
    for item in final_report["items"]:
        assert 0 <= item["value_score"] <= 100
        assert len(item["source_urls"]) >= 1
        assert all(url.startswith("https://") for url in item["source_urls"])
        assert any(url in allowed_urls for url in item["source_urls"])
