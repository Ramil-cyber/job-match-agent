"""Tests for the protected OpenAI skill gap analysis workflow."""

import asyncio
import json

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from job_match_agent.agent_core import MODEL_NAME

from job_match_agent.skill_gap import (
    SkillGapReport,
)

from job_match_agent.skill_gap_openai import (
    MAX_SKILL_GAP_OUTPUT_TOKENS,
    run_public_skill_gap_analysis,
)

from job_match_agent.public_openai import (
    PublicInputRejectedError,
)

SAMPLE_RESUME = """
Data Analyst at Example Analytics.

Built Python dashboards for monthly business reporting.
Used SQL to extract data from relational databases.

Technical skills: Python, SQL, Tableau.
""".strip()


SAMPLE_JOB_DESCRIPTION = """
Data Analyst position.

Required qualifications:
- Python programming.
- Advanced SQL query optimization.
- AWS cloud services.
""".strip()


def make_report():
    """Create a valid fictional structured report."""

    return SkillGapReport.model_validate(
        {
            "overall_guidance": (
                "Maintain Python knowledge while strengthening "
                "advanced SQL and cloud fundamentals."
            ),
            "skills": [
                {
                    "skill": "Python",
                    "importance": "required",
                    "requirement_evidence": ("Python programming."),
                    "status": "demonstrated",
                    "resume_evidence": [
                        "Built Python dashboards for monthly " "business reporting."
                    ],
                    "explanation": ("Python dashboard development " "is documented."),
                },
                {
                    "skill": "Advanced SQL",
                    "importance": "required",
                    "requirement_evidence": ("Advanced SQL query optimization."),
                    "status": "partial",
                    "resume_evidence": [
                        "Used SQL to extract data from " "relational databases."
                    ],
                    "explanation": (
                        "SQL experience is documented, "
                        "but query optimization is not demonstrated."
                    ),
                },
                {
                    "skill": "AWS",
                    "importance": "required",
                    "requirement_evidence": ("AWS cloud services."),
                    "status": "not_documented",
                    "resume_evidence": [],
                    "explanation": ("AWS experience is not documented."),
                },
            ],
            "roadmap": [
                {
                    "milestone": "30_days",
                    "objective": ("Strengthen technical foundations."),
                    "activities": [
                        {
                            "target_skills": ["Advanced SQL"],
                            "activity": (
                                "Practice query optimization " "using local PostgreSQL."
                            ),
                            "completion_criterion": (
                                "Complete five query " "optimization exercises."
                            ),
                        }
                    ],
                },
                {
                    "milestone": "60_days",
                    "objective": ("Apply knowledge through projects."),
                    "activities": [
                        {
                            "target_skills": [
                                "Python",
                                "Advanced SQL",
                            ],
                            "activity": ("Build a local analytics pipeline."),
                            "completion_criterion": (
                                "Document a reproducible pipeline "
                                "with optimized queries."
                            ),
                        }
                    ],
                },
                {
                    "milestone": "90_days",
                    "objective": ("Demonstrate cloud architecture knowledge."),
                    "activities": [
                        {
                            "target_skills": ["AWS"],
                            "activity": (
                                "Study official cloud documentation "
                                "and design a possible deployment "
                                "architecture without provisioning "
                                "paid resources."
                            ),
                            "completion_criterion": (
                                "Create an architecture diagram "
                                "and explain the service choices."
                            ),
                        }
                    ],
                },
            ],
            "clarification_questions": [
                "Have you optimized SQL queries?",
                "Have you used AWS in any previous project?",
            ],
        }
    )


def make_config(**overrides):
    """Create a fictional public configuration."""

    settings = {
        "enabled": True,
        "is_ready": True,
        "openai_api_key": "test-key",
        "max_resume_characters": 10000,
        "max_job_characters": 10000,
        "max_output_tokens": 3000,
    }

    settings.update(overrides)

    return SimpleNamespace(**settings)


def make_client():
    """Create a simulated OpenAI client."""

    client = MagicMock()

    client.moderations.create = AsyncMock(
        return_value=SimpleNamespace(results=[SimpleNamespace(flagged=False)])
    )

    client.responses.parse = AsyncMock(
        return_value=SimpleNamespace(
            status="completed",
            output_parsed=make_report(),
        )
    )

    client.close = AsyncMock()

    return client


def run_analysis(**overrides):
    """Execute the asynchronous workflow."""

    arguments = {
        "resume": SAMPLE_RESUME,
        "job_description": SAMPLE_JOB_DESCRIPTION,
        "config": make_config(),
        "safety_identifier": "test-safety-identifier",
    }

    arguments.update(overrides)

    return asyncio.run(run_public_skill_gap_analysis(**arguments))


@pytest.fixture
def client():
    """Replace the real OpenAI client with a mock."""

    simulated_client = make_client()

    with patch(
        "job_match_agent.skill_gap_openai.AsyncOpenAI",
        return_value=simulated_client,
    ) as factory:
        simulated_client.factory = factory

        yield simulated_client


def test_successful_skill_gap_analysis(client):
    report = run_analysis()

    assert isinstance(
        report,
        SkillGapReport,
    )

    assert len(report.skills) == 3

    assert len(report.roadmap) == 3

    client.factory.assert_called_once_with(
        api_key="test-key",
        timeout=90.0,
        max_retries=0,
    )

    client.moderations.create.assert_awaited_once()

    client.responses.parse.assert_awaited_once()

    client.close.assert_awaited_once()


def test_generation_settings(client):
    run_analysis()

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["model"] == MODEL_NAME

    assert arguments["text_format"] is SkillGapReport

    assert arguments["store"] is False

    assert arguments["safety_identifier"] == "test-safety-identifier"

    assert arguments["max_output_tokens"] == MAX_SKILL_GAP_OUTPUT_TOKENS


def test_request_contains_both_documents(client):
    run_analysis()

    arguments = client.responses.parse.call_args.kwargs

    messages = arguments["input"]

    assert messages[0]["role"] == "system"

    assert messages[1]["role"] == "user"

    payload = json.loads(messages[1]["content"])

    assert payload["resume"] == SAMPLE_RESUME

    assert payload["target_job_description"] == SAMPLE_JOB_DESCRIPTION


def test_moderation_runs_before_generation(client):
    def generate(**kwargs):
        client.moderations.create.assert_awaited_once()

        return SimpleNamespace(
            status="completed",
            output_parsed=make_report(),
        )

    client.responses.parse.side_effect = generate

    run_analysis()

    client.responses.parse.assert_awaited_once()


@pytest.mark.parametrize(
    "setting",
    ["enabled", "is_ready"],
)
def test_unavailable_configuration(client, setting):
    config = make_config(**{setting: False})

    with pytest.raises(
        RuntimeError,
        match="not configured",
    ):
        run_analysis(config=config)

    client.factory.assert_not_called()


def test_missing_safety_identifier(client):
    with pytest.raises(
        ValueError,
        match="safety identifier",
    ):
        run_analysis(safety_identifier=" ")

    client.factory.assert_not_called()


@pytest.mark.parametrize(
    "field",
    ["resume", "job_description"],
)
def test_missing_required_document(client, field):
    with pytest.raises(ValueError):
        run_analysis(**{field: " "})

    client.factory.assert_not_called()


@pytest.mark.parametrize(
    "field",
    ["resume", "job_description"],
)
def test_document_character_limit(client, field):
    with pytest.raises(
        ValueError,
        match="character limit",
    ):
        run_analysis(**{field: "x" * 10001})

    client.factory.assert_not_called()


@pytest.mark.parametrize(
    "configured_limit,expected_limit",
    [
        (1500, 1500),
        (5000, 3000),
    ],
)
def test_output_token_limit(
    client,
    configured_limit,
    expected_limit,
):
    config = make_config(max_output_tokens=configured_limit)

    run_analysis(config=config)

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["max_output_tokens"] == expected_limit


def test_flagged_input_is_rejected(client):
    client.moderations.create.return_value = SimpleNamespace(
        results=[SimpleNamespace(flagged=True)]
    )

    with pytest.raises(PublicInputRejectedError):
        run_analysis()

    client.responses.parse.assert_not_awaited()

    client.close.assert_awaited_once()


@pytest.mark.parametrize(
    "result_count",
    [0, 2],
)
def test_invalid_moderation_result(
    client,
    result_count,
):
    client.moderations.create.return_value = SimpleNamespace(
        results=[SimpleNamespace(flagged=False) for _ in range(result_count)]
    )

    with pytest.raises(
        RuntimeError,
        match="invalid result",
    ):
        run_analysis()

    client.responses.parse.assert_not_awaited()

    client.close.assert_awaited_once()


def test_moderation_provider_failure(client):
    client.moderations.create.side_effect = RuntimeError(
        "Moderation service unavailable"
    )

    with pytest.raises(RuntimeError):
        run_analysis()

    client.responses.parse.assert_not_awaited()

    client.close.assert_awaited_once()


def test_incomplete_generation(client):
    client.responses.parse.return_value.status = "incomplete"

    with pytest.raises(
        RuntimeError,
        match="did not complete",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_missing_parsed_output(client):
    client.responses.parse.return_value.output_parsed = None

    with pytest.raises(
        RuntimeError,
        match="no valid skill gap report",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_unsupported_resume_evidence_is_rejected(client):
    report = make_report()

    report.skills[0].resume_evidence = ["Deployed machine learning models on AWS."]

    client.responses.parse.return_value.output_parsed = report

    with pytest.raises(
        ValueError,
        match="not found in the original resume",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_unsupported_job_requirement_is_rejected(client):
    report = make_report()

    report.skills[0].requirement_evidence = "Advanced Kubernetes administration."

    client.responses.parse.return_value.output_parsed = report

    with pytest.raises(
        ValueError,
        match="not found in the job description",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_unassessed_roadmap_skill_is_rejected(client):
    report = make_report()

    report.roadmap[0].activities[0].target_skills = ["Kubernetes"]

    client.responses.parse.return_value.output_parsed = report

    with pytest.raises(
        ValueError,
        match="unassessed skill",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_unaddressed_skill_gap_is_rejected(client):
    report = make_report()

    report.roadmap[2].activities[0].target_skills = ["Python"]

    client.responses.parse.return_value.output_parsed = report

    with pytest.raises(
        ValueError,
        match="address every identified skill gap",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_invalid_roadmap_order_is_rejected(client):
    report = make_report()

    report.roadmap[0], report.roadmap[1] = (
        report.roadmap[1],
        report.roadmap[0],
    )

    client.responses.parse.return_value.output_parsed = report

    with pytest.raises(
        ValueError,
        match="chronological order",
    ):
        run_analysis()

    client.close.assert_awaited_once()


def test_generation_failure_does_not_retry(client):
    client.responses.parse.side_effect = RuntimeError("Generation service unavailable")

    with pytest.raises(RuntimeError):
        run_analysis()

    client.responses.parse.assert_awaited_once()

    client.close.assert_awaited_once()
