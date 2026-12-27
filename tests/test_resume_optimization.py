"""Tests for the evidence-grounded resume optimization workflow."""

import json

import pytest
from pydantic import ValidationError

from job_match_agent.resume_optimization import (
    build_resume_optimization_request,
    is_meaningful_rewrite,
    validate_resume_optimization,
)

SAMPLE_RESUME = "Developed forecasting models that reduced " "forecast error by 12%."

IMPROVED_BULLET = (
    "Reduced forecast error by 12% through " "the development of forecasting models."
)


def sample_report():
    return {
        "overall_feedback": "Prioritize measurable achievements.",
        "strengths": ["Quantified forecasting experience."],
        "recommended_improvements": ["Clarify the forecasting methodology."],
        "bullet_rewrites": [
            {
                "original": SAMPLE_RESUME,
                "improved": IMPROVED_BULLET,
                "explanation": (
                    "Highlights the measurable outcome "
                    "before describing the methodology."
                ),
            }
        ],
        "keyword_gaps": [],
        "clarification_questions": ["Which forecasting methods were implemented?"],
    }


def test_build_request():
    request = build_resume_optimization_request(
        SAMPLE_RESUME,
        "Python Data Analyst",
    )

    payload = json.loads(request)

    assert payload["resume"] == SAMPLE_RESUME
    assert payload["target_job_description"] == "Python Data Analyst"


def test_empty_resume_rejected():
    with pytest.raises(ValueError):
        build_resume_optimization_request("   ")


def test_valid_report():
    report = validate_resume_optimization(
        json.dumps(sample_report()),
        SAMPLE_RESUME,
    )

    assert len(report.bullet_rewrites) == 1

    assert report.bullet_rewrites[0].improved == IMPROVED_BULLET


def test_unsupported_source_rejected():
    report = sample_report()

    report["bullet_rewrites"][0]["original"] = "Managed AWS infrastructure."

    with pytest.raises(ValueError):
        validate_resume_optimization(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_missing_required_field_rejected():
    report = sample_report()

    del report["overall_feedback"]

    with pytest.raises(ValidationError):
        validate_resume_optimization(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_empty_bullet_rejected():
    report = sample_report()

    report["bullet_rewrites"][0]["original"] = " "

    with pytest.raises(ValidationError):
        validate_resume_optimization(
            json.dumps(report),
            SAMPLE_RESUME,
        )


@pytest.mark.parametrize(
    "original, improved",
    [
        (
            SAMPLE_RESUME,
            SAMPLE_RESUME,
        ),
        (
            SAMPLE_RESUME,
            SAMPLE_RESUME.upper(),
        ),
        (
            SAMPLE_RESUME,
            SAMPLE_RESUME.rstrip("."),
        ),
        (
            SAMPLE_RESUME,
            ("Created forecasting models that reduced " "forecast error by 12%."),
        ),
        (
            "Built Python dashboards for monthly reporting.",
            "Built Python dashboards to support monthly reporting.",
        ),
        (
            "Built Python dashboards for monthly reporting.",
            "Developed Python dashboards to support monthly reporting.",
        ),
    ],
)
def test_superficial_rewrites_rejected(original, improved):
    assert not is_meaningful_rewrite(original, improved)


def test_meaningful_restructuring_accepted():
    assert is_meaningful_rewrite(
        SAMPLE_RESUME,
        IMPROVED_BULLET,
    )


@pytest.mark.parametrize(
    "improved",
    [
        (
            "Reduced forecast error by 25% through "
            "the development of forecasting models."
        ),
        ("Reduced forecast error through " "the development of forecasting models."),
        (
            "Reduced forecast error by 12% through forecasting "
            "models, saving $50,000 annually."
        ),
    ],
)
def test_altered_numerical_evidence_rejected(improved):
    assert not is_meaningful_rewrite(
        SAMPLE_RESUME,
        improved,
    )


def test_superficial_rewrite_filtered():
    report = sample_report()

    report["bullet_rewrites"][0]["improved"] = SAMPLE_RESUME

    validated = validate_resume_optimization(
        json.dumps(report),
        SAMPLE_RESUME,
    )

    assert validated.bullet_rewrites == []
    assert validated.strengths
    assert validated.clarification_questions


def test_report_without_rewrites_is_valid():
    report = sample_report()

    report["bullet_rewrites"] = []

    validated = validate_resume_optimization(
        json.dumps(report),
        SAMPLE_RESUME,
    )

    assert validated.bullet_rewrites == []
    assert validated.overall_feedback


def test_unsupported_source_rejected_before_filtering():
    report = sample_report()

    report["bullet_rewrites"][0]["original"] = "Managed AWS infrastructure."

    report["bullet_rewrites"][0]["improved"] = "Managed AWS infrastructure."

    with pytest.raises(ValueError):
        validate_resume_optimization(
            json.dumps(report),
            SAMPLE_RESUME,
        )
