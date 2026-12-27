"""Tests for the protected OpenAI interview preparation workflow."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from job_match_agent.agent_core import MODEL_NAME
from job_match_agent.interview_openai import (
    MAX_INTERVIEW_OUTPUT_TOKENS,
    run_public_interview_preparation,
)
from job_match_agent.interview_preparation import (
    InterviewPreparationReport,
)
from job_match_agent.public_openai import (
    PublicInputRejectedError,
)

SAMPLE_RESUME = """
Data Analyst at Example Analytics.

Built Python dashboards for monthly reporting.
Developed forecasting models that reduced forecast error by 12%.

Bachelor of Science in Statistics.

Technical skills: Python, SQL, Tableau.
""".strip()


SAMPLE_JOB_DESCRIPTION = """
Data Analyst position.

Required qualifications:
- Python and SQL.
- Dashboard development.
- Forecasting experience.
- AWS cloud services.
""".strip()


def make_report():
    """Create a valid fictional interview report."""

    questions = [
        {
            "category": "technical",
            "question": "How have you used Python?",
            "why_asked": "The role requires Python skills.",
            "answer_mode": "experience",
            "suggested_answer": ("I built Python dashboards for monthly reporting."),
            "resume_evidence": ["Built Python dashboards for monthly reporting."],
            "preparation_tip": "Review your dashboard workflow.",
            "star_framework": None,
        },
        {
            "category": "technical",
            "question": "How would you evaluate a forecast?",
            "why_asked": "The role requires forecasting knowledge.",
            "answer_mode": "conceptual",
            "suggested_answer": (
                "I would use time-based validation and "
                "appropriate forecasting error metrics."
            ),
            "resume_evidence": [],
            "preparation_tip": "Review forecasting evaluation metrics.",
            "star_framework": None,
        },
        {
            "category": "behavioral",
            "question": "Describe an analytical achievement.",
            "why_asked": "The interviewer wants evidence of impact.",
            "answer_mode": "experience",
            "suggested_answer": (
                "I developed forecasting models that reduced " "forecast error by 12%."
            ),
            "resume_evidence": [
                "Developed forecasting models that reduced " "forecast error by 12%."
            ],
            "preparation_tip": (
                "Prepare the actual situation and task before "
                "constructing a complete STAR answer."
            ),
            "star_framework": None,
        },
        {
            "category": "behavioral",
            "question": "Describe a challenging team interaction.",
            "why_asked": "The role requires collaboration.",
            "answer_mode": "clarification",
            "suggested_answer": (
                "Choose a genuine professional or academic "
                "example and explain your actions and outcome."
            ),
            "resume_evidence": [],
            "preparation_tip": ("Prepare an example supported by your experience."),
            "star_framework": None,
        },
        {
            "category": "hr",
            "question": "Why are you interested in this role?",
            "why_asked": "The employer wants to understand motivation.",
            "answer_mode": "clarification",
            "suggested_answer": (
                "Connect your genuine motivation with your "
                "analytics background and career goals."
            ),
            "resume_evidence": ["Data Analyst at Example Analytics."],
            "preparation_tip": "Research the employer.",
            "star_framework": None,
        },
        {
            "category": "skill_gap",
            "question": "What experience do you have with AWS?",
            "why_asked": "AWS is listed in the job requirements.",
            "answer_mode": "clarification",
            "suggested_answer": (
                "Clarify whether you have AWS experience "
                "without claiming unsupported qualifications."
            ),
            "resume_evidence": [],
            "preparation_tip": "Review relevant cloud services.",
            "star_framework": None,
        },
    ]

    return InterviewPreparationReport.model_validate(
        {
            "overall_guidance": (
                "Prepare truthful examples of analytics experience "
                "and clarify your cloud knowledge."
            ),
            "questions": questions,
            "preparation_recommendations": [
                "Review Python dashboards.",
                "Prepare a forecasting example.",
                "Clarify AWS experience.",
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
    """Create an OpenAI client that never contacts the API."""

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


def run_preparation(**overrides):
    """Execute the async workflow from a synchronous test."""

    arguments = {
        "resume": SAMPLE_RESUME,
        "job_description": SAMPLE_JOB_DESCRIPTION,
        "config": make_config(),
        "safety_identifier": "test-safety-identifier",
    }

    arguments.update(overrides)

    return asyncio.run(run_public_interview_preparation(**arguments))


def test_successful_interview_preparation():
    client = make_client()

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ) as factory:
        report = run_preparation()

    assert isinstance(
        report,
        InterviewPreparationReport,
    )

    assert len(report.questions) == 6

    factory.assert_called_once_with(
        api_key="test-key",
        timeout=90.0,
        max_retries=0,
    )

    client.moderations.create.assert_awaited_once()
    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()


def test_generation_settings():
    client = make_client()

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        run_preparation()

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["model"] == MODEL_NAME

    assert arguments["text_format"] is InterviewPreparationReport

    assert arguments["store"] is False

    assert arguments["safety_identifier"] == "test-safety-identifier"

    assert arguments["max_output_tokens"] == MAX_INTERVIEW_OUTPUT_TOKENS


def test_request_contains_source_documents():
    client = make_client()

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        run_preparation()

    arguments = client.responses.parse.call_args.kwargs

    messages = arguments["input"]

    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"

    payload = json.loads(messages[1]["content"])

    assert payload["resume"] == SAMPLE_RESUME

    assert payload["target_job_description"] == SAMPLE_JOB_DESCRIPTION


def test_moderation_runs_before_generation():
    client = make_client()

    def generate(**kwargs):
        client.moderations.create.assert_awaited_once()

        return SimpleNamespace(
            status="completed",
            output_parsed=make_report(),
        )

    client.responses.parse.side_effect = generate

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        run_preparation()

    client.responses.parse.assert_awaited_once()


@pytest.mark.parametrize(
    "setting",
    ["enabled", "is_ready"],
)
def test_unavailable_configuration(setting):
    config = make_config(**{setting: False})

    with patch("job_match_agent.interview_openai.AsyncOpenAI") as factory:

        with pytest.raises(
            RuntimeError,
            match="not configured",
        ):
            run_preparation(config=config)

    factory.assert_not_called()


def test_missing_safety_identifier():
    with patch("job_match_agent.interview_openai.AsyncOpenAI") as factory:

        with pytest.raises(
            ValueError,
            match="safety identifier",
        ):
            run_preparation(safety_identifier=" ")

    factory.assert_not_called()


@pytest.mark.parametrize(
    "field",
    ["resume", "job_description"],
)
def test_missing_required_document(field):
    with patch("job_match_agent.interview_openai.AsyncOpenAI") as factory:

        with pytest.raises(ValueError):
            run_preparation(**{field: " "})

    factory.assert_not_called()


@pytest.mark.parametrize(
    "field",
    ["resume", "job_description"],
)
def test_document_character_limit(field):
    with patch("job_match_agent.interview_openai.AsyncOpenAI") as factory:

        with pytest.raises(
            ValueError,
            match="character limit",
        ):
            run_preparation(**{field: "x" * 10001})

    factory.assert_not_called()


@pytest.mark.parametrize(
    "configured_limit,expected_limit",
    [
        (1500, 1500),
        (5000, 3000),
    ],
)
def test_output_token_limit(
    configured_limit,
    expected_limit,
):
    client = make_client()

    config = make_config(max_output_tokens=configured_limit)

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        run_preparation(config=config)

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["max_output_tokens"] == expected_limit


def test_flagged_input_is_rejected():
    client = make_client()

    client.moderations.create.return_value = SimpleNamespace(
        results=[SimpleNamespace(flagged=True)]
    )

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(PublicInputRejectedError):
            run_preparation()

    client.responses.parse.assert_not_awaited()
    client.close.assert_awaited_once()


@pytest.mark.parametrize(
    "result_count",
    [0, 2],
)
def test_invalid_moderation_result(result_count):
    client = make_client()

    client.moderations.create.return_value = SimpleNamespace(
        results=[SimpleNamespace(flagged=False) for _ in range(result_count)]
    )

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            RuntimeError,
            match="invalid result",
        ):
            run_preparation()

    client.responses.parse.assert_not_awaited()
    client.close.assert_awaited_once()


def test_moderation_provider_failure():
    client = make_client()

    client.moderations.create.side_effect = RuntimeError(
        "Moderation service unavailable"
    )

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(RuntimeError):
            run_preparation()

    client.responses.parse.assert_not_awaited()
    client.close.assert_awaited_once()


def test_incomplete_generation():
    client = make_client()

    client.responses.parse.return_value.status = "incomplete"

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            RuntimeError,
            match="did not complete",
        ):
            run_preparation()

    client.close.assert_awaited_once()


def test_missing_parsed_output():
    client = make_client()

    client.responses.parse.return_value.output_parsed = None

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            RuntimeError,
            match="no valid interview preparation report",
        ):
            run_preparation()

    client.close.assert_awaited_once()


def test_unsupported_evidence_is_rejected():
    client = make_client()

    report = make_report()

    report.questions[0].resume_evidence = ["Deployed production models on AWS."]

    client.responses.parse.return_value.output_parsed = report

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            ValueError,
            match="not found",
        ):
            run_preparation()

    client.close.assert_awaited_once()


def test_unsupported_numerical_claim_is_rejected():
    client = make_client()

    report = make_report()

    report.questions[2].suggested_answer = "I reduced forecast error by 50%."

    client.responses.parse.return_value.output_parsed = report

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            ValueError,
            match="unsupported numerical claims",
        ):
            run_preparation()

    client.close.assert_awaited_once()


def test_generation_failure_does_not_retry():
    client = make_client()

    client.responses.parse.side_effect = RuntimeError("Generation service unavailable")

    with patch(
        "job_match_agent.interview_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(RuntimeError):
            run_preparation()

    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()
