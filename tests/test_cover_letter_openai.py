"""Offline tests for the protected cover letter OpenAI workflow."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from job_match_agent.cover_letter import CoverLetterReport
from job_match_agent.cover_letter_openai import (
    run_public_cover_letter_generation,
)
from job_match_agent.public_openai import (
    PublicInputRejectedError,
)


SAMPLE_RESUME = (
    "Developed forecasting models that reduced "
    "forecast error by 12%."
)

SAMPLE_JOB_DESCRIPTION = (
    "Data Analyst position requiring forecasting experience."
)


def make_config():
    """Create a fictional public analysis configuration."""

    return SimpleNamespace(
        enabled=True,
        is_ready=True,
        openai_api_key="test-key",
        max_resume_characters=10000,
        max_job_characters=10000,
        max_output_tokens=3000,
    )


def make_report():
    """Create a fictional structured cover letter report."""

    return CoverLetterReport(
        paragraphs=[
            {
                "text": (
                    "I am interested in the Data Analyst position "
                    "and the opportunity to contribute to "
                    "data-driven decision-making."
                ),
                "resume_evidence": [],
            },
            {
                "text": (
                    "My forecasting experience includes developing "
                    "models that reduced forecast error by 12%. "
                    "This experience aligns with the forecasting "
                    "requirements of the position."
                ),
                "resume_evidence": [
                    SAMPLE_RESUME,
                ],
            },
            {
                "text": (
                    "I would welcome the opportunity to discuss "
                    "how I could contribute to your analytical "
                    "initiatives. Thank you for considering "
                    "my application."
                ),
                "resume_evidence": [],
            },
        ],
        review_notes=[],
    )


def make_client():
    """Create a mocked OpenAI client without network access."""

    return SimpleNamespace(
        moderations=SimpleNamespace(
            create=AsyncMock(
                return_value=SimpleNamespace(
                    results=[
                        SimpleNamespace(flagged=False)
                    ]
                )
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


def run_generation(
    config=None,
    resume=SAMPLE_RESUME,
    job_description=SAMPLE_JOB_DESCRIPTION,
    tone="professional",
    safety_identifier="test-user",
):
    """Execute the asynchronous workflow for offline tests."""

    return asyncio.run(
        run_public_cover_letter_generation(
            resume=resume,
            job_description=job_description,
            tone=tone,
            config=(
                config
                if config is not None
                else make_config()
            ),
            safety_identifier=safety_identifier,
        )
    )


def test_successful_generation():
    client = make_client()

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ) as factory:
        report = run_generation(tone="confident")

    assert isinstance(report, CoverLetterReport)
    assert len(report.paragraphs) == 3
    assert "12%" in report.paragraphs[1].text

    client.moderations.create.assert_awaited_once()
    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()

    assert factory.call_args.kwargs["max_retries"] == 0
    assert factory.call_args.kwargs["timeout"] == 90.0

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["max_output_tokens"] == 2500
    assert arguments["store"] is False
    assert arguments["safety_identifier"] == "test-user"
    assert arguments["text_format"] is CoverLetterReport

    payload = json.loads(
        arguments["input"][1]["content"]
    )

    assert payload["resume"] == SAMPLE_RESUME
    assert (
        payload["target_job_description"]
        == SAMPLE_JOB_DESCRIPTION
    )
    assert payload["writing_tone"] == "confident"


def test_flagged_input_rejected():
    client = make_client()

    client.moderations.create.return_value = (
        SimpleNamespace(
            results=[
                SimpleNamespace(flagged=True)
            ]
        )
    )

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(PublicInputRejectedError):
            run_generation()

    client.responses.parse.assert_not_awaited()
    client.close.assert_awaited_once()


@pytest.mark.parametrize("result_count", [0, 2])
def test_invalid_moderation_result_rejected(result_count):
    client = make_client()

    client.moderations.create.return_value = (
        SimpleNamespace(
            results=[
                SimpleNamespace(flagged=False)
                for _ in range(result_count)
            ]
        )
    )

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(RuntimeError):
            run_generation()

    client.responses.parse.assert_not_awaited()
    client.close.assert_awaited_once()


@pytest.mark.parametrize(
    "status, has_report",
    [
        ("incomplete", True),
        ("completed", False),
    ],
)
def test_invalid_response_rejected(status, has_report):
    client = make_client()

    client.responses.parse.return_value = (
        SimpleNamespace(
            status=status,
            output_parsed=(
                make_report()
                if has_report
                else None
            ),
        )
    )

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(RuntimeError):
            run_generation()

    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()


def test_unsupported_resume_evidence_rejected():
    client = make_client()
    report = make_report()

    report.paragraphs[1].resume_evidence.append(
        "Managed AWS infrastructure."
    )

    client.responses.parse.return_value.output_parsed = report

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            ValueError,
            match="not found",
        ):
            run_generation()

    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()


def test_unsupported_numerical_claim_rejected():
    client = make_client()
    report = make_report()

    report.paragraphs[1].text = (
        report.paragraphs[1].text.replace(
            "12%",
            "25%",
        )
    )

    client.responses.parse.return_value.output_parsed = report

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            ValueError,
            match="unsupported numerical",
        ):
            run_generation()

    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()


@pytest.mark.parametrize(
    "resume, job_description, tone",
    [
        (
            "",
            SAMPLE_JOB_DESCRIPTION,
            "professional",
        ),
        (
            SAMPLE_RESUME,
            "",
            "professional",
        ),
        (
            "x" * 10001,
            SAMPLE_JOB_DESCRIPTION,
            "professional",
        ),
        (
            SAMPLE_RESUME,
            "x" * 10001,
            "professional",
        ),
        (
            SAMPLE_RESUME,
            SAMPLE_JOB_DESCRIPTION,
            "unsupported",
        ),
    ],
)
def test_invalid_inputs_do_not_call_openai(
    resume,
    job_description,
    tone,
):
    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI"
    ) as factory:

        with pytest.raises(ValueError):
            run_generation(
                resume=resume,
                job_description=job_description,
                tone=tone,
            )

    factory.assert_not_called()


def test_missing_safety_identifier_rejected():
    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI"
    ) as factory:

        with pytest.raises(
            ValueError,
            match="safety identifier",
        ):
            run_generation(safety_identifier=" ")

    factory.assert_not_called()


@pytest.mark.parametrize(
    "setting",
    ["enabled", "is_ready"],
)
def test_disabled_configuration_does_not_call_openai(setting):
    config = make_config()

    setattr(config, setting, False)

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI"
    ) as factory:

        with pytest.raises(RuntimeError):
            run_generation(config=config)

    factory.assert_not_called()


def test_generation_failure_does_not_retry():
    client = make_client()

    client.responses.parse.side_effect = RuntimeError(
        "Simulated generation failure."
    )

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        with pytest.raises(
            RuntimeError,
            match="Simulated generation failure",
        ):
            run_generation()

    client.moderations.create.assert_awaited_once()
    client.responses.parse.assert_awaited_once()
    client.close.assert_awaited_once()


def test_lower_configured_token_limit_is_respected():
    client = make_client()
    config = make_config()

    config.max_output_tokens = 1000

    with patch(
        "job_match_agent.cover_letter_openai.AsyncOpenAI",
        return_value=client,
    ):
        run_generation(config=config)

    arguments = client.responses.parse.call_args.kwargs

    assert arguments["max_output_tokens"] == 1000