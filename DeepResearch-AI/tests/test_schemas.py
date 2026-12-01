import pytest
from pydantic import ValidationError

from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.schemas.research import ComparisonReport, ProductComparisonItem, SearchPlan


def test_search_plan_valid() -> None:
    plan = SearchPlan(
        category="Laptop",
        budget_max=35000,
        currency="TRY",
        must_have_features=["16GB RAM", "sessiz"],
        search_queries=["35000 TL yazılım laptop önerisi"],
    )
    assert plan.category == "Laptop"
    assert plan.budget_max == 35000


def test_comparison_item_requires_valid_score_and_source() -> None:
    with pytest.raises(ValidationError):
        ProductComparisonItem(
            name="Laptop X",
            estimated_price="34000 TL",
            value_score=120,  # out of 0-100 range
            source_urls=["https://example.com"],
        )

    with pytest.raises(ValidationError):
        ProductComparisonItem(
            name="Laptop X",
            estimated_price="34000 TL",
            value_score=85,
            source_urls=[],  # at least 1 source URL required
        )


def test_comparison_report_valid() -> None:
    report = ComparisonReport(
        query="laptop öner",
        summary="Özet",
        winner_recommendation="Laptop A",
        items=[
            ProductComparisonItem(
                name="Laptop A",
                estimated_price="33.500 TL",
                pros=["Sessiz"],
                cons=["Ağır"],
                key_specs={"RAM": "16GB"},
                value_score=88,
                source_urls=["https://example.com/a"],
            )
        ],
    )
    assert len(report.items) == 1


def test_openai_compatible_extract_json() -> None:
    raw = '<think>reasoning</think>\n```json\n{"category": "Laptop"}\n```'
    assert OpenAICompatibleProvider._extract_json(raw) == '{"category": "Laptop"}'
