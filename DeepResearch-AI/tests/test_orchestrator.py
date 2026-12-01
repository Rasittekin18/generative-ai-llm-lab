import asyncio
from typing import TypeVar

from pydantic import BaseModel

from app.agents.orchestrator import ResearchOrchestrator
from app.llm.base import LLMProvider
from app.schemas.research import (
    ComparisonReport,
    CriticAssessment,
    ProductComparisonItem,
    ScrapedSource,
    SearchPlan,
    SearchResult,
)

T = TypeVar("T", bound=BaseModel)


class MockLLMProvider(LLMProvider):
    """Deterministic mock LLM for testing the full multi-agent pipeline."""

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
        system_instruction: str | None = None,
    ) -> T:
        if response_model is SearchPlan:
            return SearchPlan(
                category="Laptop",
                budget_max=35000,
                currency="TRY",
                must_have_features=["sessiz", "16GB RAM"],
                search_queries=["sessiz laptop 35000 tl"],
            )  # type: ignore[return-value]
        if response_model is CriticAssessment:
            return CriticAssessment(
                is_sufficient=True,
                missing_aspects=[],
                contradictions=[],
                follow_up_queries=[],
            )  # type: ignore[return-value]
        if response_model is ComparisonReport:
            return ComparisonReport(
                query="35000 TL sessiz laptop",
                summary="İki güçlü model karşılaştırıldı.",
                winner_recommendation="Model X",
                items=[
                    ProductComparisonItem(
                        name="Model X",
                        estimated_price="34.000 TL",
                        pros=["Sessiz fan", "16GB RAM"],
                        cons=["Ekran 60Hz"],
                        key_specs={"CPU": "Ryzen 7", "RAM": "16GB"},
                        value_score=91,
                        source_urls=["https://example.com/model-x"],
                    )
                ],
                caveats=["Fiyatlar satıcıya göre değişebilir."],
            )  # type: ignore[return-value]
        raise ValueError(f"Unexpected model: {response_model}")

    async def generate_text(self, prompt: str, system_instruction: str | None = None) -> str:
        return "mock text"


class MockSearcher:
    async def search_many(self, queries: list[str], max_total: int = 8) -> list[SearchResult]:
        return [
            SearchResult(
                url="https://example.com/model-x",
                title="Model X İnceleme",
                snippet="Model X 34.000 TL fiyatıyla sessiz ve 16GB RAM sunuyor.",
            )
        ]


class MockFetcher:
    async def fetch_many(self, results: list[SearchResult]) -> list[ScrapedSource]:
        return [
            ScrapedSource(
                url=r.url,
                title=r.title,
                snippet=r.snippet,
                content=(
                    "Model X 34.000 TL fiyatıyla yazılım geliştirme için çok sessiz çalışan "
                    "Ryzen 7 işlemcili ve 16GB RAM kapasiteli bir dizüstü bilgisayardır."
                ),
                domain="example.com",
            )
            for r in results
        ]


def test_orchestrator_end_to_end() -> None:
    orchestrator = ResearchOrchestrator(
        llm=MockLLMProvider(),
        searcher=MockSearcher(),  # type: ignore[arg-type]
        fetcher=MockFetcher(),  # type: ignore[arg-type]
    )

    async def _collect() -> list[dict]:
        return [event async for event in orchestrator.run_stream("35000 TL sessiz laptop")]

    events = asyncio.run(_collect())
    stages = [e["stage"] for e in events]

    assert stages[0] == "planning"
    assert "indexing" in stages
    assert "critiquing" in stages
    assert stages[-1] == "completed"
    assert events[-1]["data"]["winner_recommendation"] == "Model X"
