from app.llm.base import LLMProvider
from app.schemas.research import CriticAssessment, EvidenceChunk, SearchPlan

CRITIC_SYSTEM = (
    "You are a strict fact-checking Critic Agent. Review the user's SearchPlan and the retrieved "
    "web evidence chunks. Identify any missing critical specs (e.g. price, battery, RAM/upgradeability, "
    "real drawbacks) or contradictions across sources. If key information is missing, set "
    "is_sufficient=False and propose up to 2 targeted follow-up search queries."
)


class CriticAgent:
    """Evaluates evidence completeness and flags contradictions."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    async def evaluate(self, plan: SearchPlan, evidence: list[EvidenceChunk]) -> CriticAssessment:
        """Assess whether retrieved evidence is sufficient for an accurate comparison."""
        formatted_evidence = "\n\n".join(
            f"[{idx + 1}] ({chunk.url}) {chunk.title}:\n{chunk.text}"
            for idx, chunk in enumerate(evidence[:10])
        )
        prompt = (
            f"SearchPlan:\n{plan.model_dump_json(indent=2)}\n\n"
            f"Collected Evidence:\n{formatted_evidence or 'NO EVIDENCE COLLECTED'}\n\n"
            "Evaluate sufficiency and list any missing aspects or contradictions."
        )
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=CriticAssessment,
            system_instruction=CRITIC_SYSTEM,
        )
