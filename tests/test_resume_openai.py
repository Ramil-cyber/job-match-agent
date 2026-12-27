"""Offline tests for the resume optimization OpenAI workflow."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from job_match_agent.public_openai import PublicInputRejectedError
from job_match_agent.resume_openai import (
    run_public_resume_optimization,
)
from job_match_agent.resume_optimization import (
    ResumeOptimizationReport,
)

SAMPLE_RESUME = "Developed forecasting models that reduced " "forecast error by 12%."


def make_config():
    return SimpleNamespace(
        enabled=True,
        is_ready=True,
        openai_api_key="test-key",
        max_resume_characters=10000,
        max_job_characters=10000,
        max_output_tokens=3000,
    )


def make_report():
    return ResumeOptimizationReport(
        overall_feedback="Prioritize measurable achievements.",
        strengths=["Quantified forecasting experience."],
        recommended_improvements=["Clarify the forecasting methodology."],
        bullet_rewrites=[
            {
                "original": SAMPLE_RESUME,
                "improved": (
                    "Reduced forecast error by 12% through "
                    "the development of forecasting models."
                ),
                "explanation": (
                    "Highlights the measurable result "
                    "before describing the methodology."
                ),
            },
        ],
        keyword_gaps=[],
        clarification_questions=["Which forecasting methods were implemented?"],
    )


def make_client():
    return SimpleNamespace(
        moderations=SimpleNamespace(
            create=AsyncMock(
                return_value=SimpleNamespace(results=[SimpleNamespace(flagged=False)])
            )
        ),
        responses=SimpleNamespace(
            parse=AsyncMock(
                return_value=SimpleNamespace(
                    status="completed",
                    output_parsed=make_report(),
                )
            )
        ),
        close=AsyncMock(),
    )


def run_optimization(
    config=None,
    resume=SAMPLE_RESUME,
    job_description="",
):
    return asyncio.run(
        run_public_resume_optimization(
            resume=resume,
            job_description=job_description,
            config=config if config is not None else make_config(),
            safety_identifier="test-user",
        )
    )


def test_successful_optimization():
    client = make_client()

    with patch(
        "job_match_agent.resume_openai.AsyncOpenAI",
        return_value=client,
    ) as factory:
        report = run_optimization()

    assert isinstance(report, ResumeOptimizationReport)
    assert len(report.bullet_rewrites) == 1

    client.moderations.create.assert_awaited_once()
    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()

    assert factory.call_args.kwargs["max_retries"] == 0

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["max_output_tokens"] == 2500
    assert arguments["store"] is False
    assert arguments["safety_identifier"] == "test-user"


def test_flagged_input_rejected():
    client = make_client()

    client.moderations.create.return_value = SimpleNamespace(
        results=[SimpleNamespace(flagged=True)]
    )

    with patch(
        "job_match_agent.resume_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(PublicInputRejectedError):
            run_optimization()

    client.responses.parse.assert_not_awaited()
    client.close.assert_awaited_once()


def test_invalid_moderation_result_rejected():
    client = make_client()

    client.moderations.create.return_value = SimpleNamespace(results=[])

    with patch(
        "job_match_agent.resume_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(RuntimeError):
            run_optimization()

    client.responses.parse.assert_not_awaited()


@pytest.mark.parametrize(
    "status, has_report",
    [
        ("incomplete", True),
        ("completed", False),
    ],
)
def test_invalid_response_rejected(status, has_report):
    client = make_client()

    client.responses.parse.return_value = SimpleNamespace(
        status=status,
        output_parsed=make_report() if has_report else None,
    )

    with patch(
        "job_match_agent.resume_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(RuntimeError):
            run_optimization()

    client.close.assert_awaited_once()


def test_unsupported_resume_evidence_rejected():
    client = make_client()
    report = make_report()

    report.bullet_rewrites[0].original = "Managed AWS infrastructure."

    client.responses.parse.return_value.output_parsed = report

    with patch(
        "job_match_agent.resume_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(ValueError):
            run_optimization()


@pytest.mark.parametrize(
    "resume, job_description",
    [
        ("", ""),
        ("x" * 10001, ""),
        (SAMPLE_RESUME, "x" * 10001),
    ],
)
def test_invalid_inputs_do_not_call_openai(
    resume,
    job_description,
):
    with patch("job_match_agent.resume_openai.AsyncOpenAI") as factory:

        with pytest.raises(ValueError):
            run_optimization(
                resume=resume,
                job_description=job_description,
            )

    factory.assert_not_called()


@pytest.mark.parametrize(
    "setting",
    ["enabled", "is_ready"],
)
def test_disabled_configuration_does_not_call_openai(setting):
    config = make_config()

    setattr(config, setting, False)

    with patch("job_match_agent.resume_openai.AsyncOpenAI") as factory:

        with pytest.raises(RuntimeError):
            run_optimization(config=config)

    factory.assert_not_called()


def test_superficial_rewrite_filtered_without_retry():
    client = make_client()
    report = make_report()

    report.bullet_rewrites[0].improved = SAMPLE_RESUME

    client.responses.parse.return_value.output_parsed = report

    with patch(
        "job_match_agent.resume_openai.AsyncOpenAI",
        return_value=client,
    ):
        result = run_optimization()

    assert result.bullet_rewrites == []
    assert result.strengths

    client.moderations.create.assert_awaited_once()
    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()
