from app.llm.base import LLMProvider
from app.schemas.research import SearchPlan

PLANNER_SYSTEM = (
    "You are a senior product research planner. Given a user's purchase or decision request, "
    "extract constraints (category, budget, currency, must-have features) and generate 3-4 "
    "clean, natural web search queries (without boolean operators or quotes; mix 2 Turkish buying-guide/review "
    "queries and 1-2 English review queries if helpful) to find concrete product models, prices, and reviews."
)


class PlannerAgent:
    """Converts a free-form user request into a structured SearchPlan."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    async def create_plan(self, user_query: str) -> SearchPlan:
        """Generate a structured SearchPlan from the user's query."""
        prompt = f"User Request:\n{user_query}\n\nProduce a focused SearchPlan."
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=SearchPlan,
            system_instruction=PLANNER_SYSTEM,
        )
