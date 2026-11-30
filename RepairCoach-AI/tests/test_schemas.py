"""Unit tests for Pydantic v2 diagnostic schemas and configuration."""

import pytest
from pydantic import ValidationError

from repair_coach.llm import MissingAPIKeyError, validate_google_api_key
from repair_coach.config import Settings
from repair_coach.schemas import (
    DeviceIntake,
    DiagnosticRoundDecision,
    Hypothesis,
    RepairPlan,
    SafetyAssessment,
)


def test_device_intake_defaults():
    intake = DeviceIntake(device_type="Kombi", error_code="F28")
    assert intake.brand == "Bilinmiyor"
    assert intake.model == "Bilinmiyor"
    assert intake.symptoms == []


def test_hypothesis_probability_bounds():
    with pytest.raises(ValidationError):
        Hypothesis(
            id="H1",
            title="Geçersiz olasılık",
            probability=1.5,
            reasoning="Test",
            verification_hint="Test",
        )


def test_safety_assessment_literal_validation():
    safety = SafetyAssessment(
        risk_level="critical",
        hazards=["Doğal gaz kokusu"],
        can_proceed_diy=False,
        immediate_precautions=["Ana vanayı kapatın"],
        rationale="Gaz kaçağı riski",
    )
    assert safety.can_proceed_diy is False

    with pytest.raises(ValidationError):
        SafetyAssessment(
            risk_level="extreme",  # type: ignore[arg-type]
            can_proceed_diy=False,
            rationale="Geçersiz seviye",
        )


def test_diagnostic_round_requires_at_least_one_hypothesis():
    with pytest.raises(ValidationError):
        DiagnosticRoundDecision(hypotheses=[], action="finalize")


def test_repair_plan_model_dump():
    plan = RepairPlan(
        root_cause="Tıkalı yoğuşma sifonu",
        confidence=0.88,
        diy_feasible=True,
        difficulty="kolay",
        estimated_cost_note="Maliyetsiz temizlik",
        step_by_step_steps=["Sifonu temizleyin", "Cihazı resetleyin"],
        technician_handoff_summary="F28 sonrası drenaj temizlendi.",
    )
    dumped = plan.model_dump()
    assert dumped["diy_feasible"] is True
    assert dumped["difficulty"] == "kolay"


def test_validate_google_api_key_rejects_placeholder(tmp_path):
    cfg = Settings(
        google_api_key="your_gemini_api_key_here",
        data_dir=tmp_path,
        chroma_dir=tmp_path / "chroma",
        checkpoint_db_path=tmp_path / "cp.db",
        sample_manuals_dir=tmp_path / "samples",
    )
    with pytest.raises(MissingAPIKeyError):
        validate_google_api_key(cfg)
