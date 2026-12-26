"""Tests for the evidence-grounded resume optimization workflow."""

import json

import pytest
from pydantic import ValidationError

from job_match_agent.resume_optimization import (
    build_resume_optimization_request,
    validate_resume_optimization,
)

SAMPLE_RESUME = "Built Python dashboards for monthly reporting."


def sample_report():
    return {
        "overall_feedback": "Use clearer action-oriented language.",
        "strengths": ["Demonstrates Python experience."],
        "recommended_improvements": ["Clarify the reporting audience."],
        "bullet_rewrites": [
            {
                "original": SAMPLE_RESUME,
                "improved": (
                    "Developed Python dashboards " "to support monthly reporting."
                ),
                "explanation": "Improves professional wording.",
            }
        ],
        "keyword_gaps": [],
        "clarification_questions": ["Who used the dashboards?"],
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
