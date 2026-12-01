from collections.abc import AsyncGenerator
from typing import Any

from app.agents.critic import CriticAgent
from app.agents.planner import PlannerAgent
from app.agents.reporter import ReporterAgent
from app.llm.base import LLMProvider
from app.rag.vector_store import EphemeralVectorStore
from app.schemas.research import ComparisonReport
from app.scraping.fetcher import PageFetcher
from app.scraping.search import WebSearcher


class ResearchOrchestrator:
    """Coordinates the end-to-end multi-agent research workflow with live progress events."""

    def __init__(
        self,
        llm: LLMProvider,
        searcher: WebSearcher | None = None,
        fetcher: PageFetcher | None = None,
        max_scrape_sources: int = 6,
    ) -> None:
        self.planner = PlannerAgent(llm)
        self.critic = CriticAgent(llm)
        self.reporter = ReporterAgent(llm)
        self.searcher = searcher or WebSearcher()
        self.fetcher = fetcher or PageFetcher()
        self.max_scrape_sources = max_scrape_sources

    async def run_stream(self, user_query: str) -> AsyncGenerator[dict[str, Any], None]:
        """Execute the pipeline and yield SSE-friendly progress dictionaries."""
        yield {"stage": "planning", "message": "İstek analiz ediliyor ve arama planı oluşturuluyor..."}
        plan = await self.planner.create_plan(user_query)
        yield {
            "stage": "planned",
            "message": f"{len(plan.search_queries)} sorgu oluşturuldu: " + " | ".join(plan.search_queries),
            "data": plan.model_dump(),
        }

        yield {"stage": "searching", "message": "Web üzerinde paralel arama yapılıyor..."}
        search_results = await self.searcher.search_many(
            plan.search_queries, max_total=self.max_scrape_sources
        )
        yield {
            "stage": "scraping",
            "message": f"{len(search_results)} kaynak bulundu, içerikler paralel indiriliyor...",
        }

        sources = await self.fetcher.fetch_many(search_results)
        vector_store = EphemeralVectorStore()
        chunk_count = vector_store.index_sources(sources)
        domains = ", ".join(sorted({s.domain for s in sources})[:5])
        yield {
            "stage": "indexing",
            "message": f"{len(sources)} kaynaktan ({domains}) {chunk_count} bilgi parçası RAG indeksine eklendi.",
        }

        evidence = vector_store.retrieve(user_query, top_k=10)
        yield {"stage": "critiquing", "message": "Critic Agent toplanan kanıtları ve eksikleri denetliyor..."}
        critic_result = await self.critic.evaluate(plan, evidence)

        if not critic_result.is_sufficient and critic_result.follow_up_queries:
            yield {
                "stage": "follow_up",
                "message": f"Eksik bilgiler için {len(critic_result.follow_up_queries)} ek arama yapılıyor...",
            }
            extra_results = await self.searcher.search_many(
                critic_result.follow_up_queries, max_total=3
            )
            extra_sources = await self.fetcher.fetch_many(extra_results)
            if extra_sources:
                vector_store.index_sources(extra_sources)
                evidence = vector_store.retrieve(user_query, top_k=14)

        if not evidence:
            raise RuntimeError(
                "Web aramasından yeterli kaynak içerik çekilemedi. Lütfen internet bağlantınızı kontrol edip sorguyu biraz daha genel yazarak tekrar deneyin."
            )

        yield {"stage": "reporting", "message": "Karşılaştırma matrisi ve puanlama hazırlanıyor..."}
        report: ComparisonReport = await self.reporter.generate_report(
            user_query=user_query,
            plan=plan,
            evidence=evidence,
            critic=critic_result,
        )
        yield {
            "stage": "completed",
            "message": "Araştırma tamamlandı.",
            "data": report.model_dump(),
        }
