from app.llm.base import LLMProvider
from app.schemas.research import ComparisonReport, CriticAssessment, EvidenceChunk, SearchPlan

REPORTER_SYSTEM = (
    "You are an objective Buyer & Technical Analyst Reporter Agent. Using the provided "
    "evidence chunks, produce a structured ComparisonReport in the same language as the user's query. "
    "IMPORTANT RULES:\n"
    "1. You MUST extract at least 2 to 4 concrete product/option candidates mentioned in the evidence "
    "into the `items` list (never return an empty `items` list if any products appear in the evidence).\n"
    "2. Every item MUST cite at least one exact SOURCE_URL from the provided evidence.\n"
    "3. Only state specs/prices supported by the evidence; for missing specs use 'Belirtilmemiş' and mention gaps in `caveats`."
)


class ReporterAgent:
    """Synthesizes verified evidence into a structured ComparisonReport."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    async def generate_report(
        self,
        user_query: str,
        plan: SearchPlan,
        evidence: list[EvidenceChunk],
        critic: CriticAssessment,
    ) -> ComparisonReport:
        """Produce the final ComparisonReport grounded in retrieved evidence."""
        formatted_evidence = "\n\n".join(
            f"SOURCE_URL: {chunk.url}\nTITLE: {chunk.title}\nCONTENT: {chunk.text}"
            for chunk in evidence[:14]
        )
        prompt = (
            f"User Query: {user_query}\n\n"
            f"Search Plan:\n{plan.model_dump_json(indent=2)}\n\n"
            f"Critic Notes:\n{critic.model_dump_json(indent=2)}\n\n"
            f"Verified Evidence:\n{formatted_evidence}\n\n"
            "Generate a clear ComparisonReport with 2 to 4 candidates in `items`, each with `source_urls` from above."
        )
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=ComparisonReport,
            system_instruction=REPORTER_SYSTEM,
        )
