"""Offline tests for evidence-grounded cover letter generation."""

import json

import pytest
from pydantic import ValidationError

from job_match_agent.cover_letter import (
    CoverLetterReport,
    build_cover_letter_request,
    validate_cover_letter,
)

SAMPLE_RESUME = """
Candidate: Alex Morgan

Professional Experience
Data Analyst | Example Analytics

- Built Python dashboards for monthly business reporting.
- Developed forecasting models that reduced forecast error by 12%.

Education
Bachelor of Science in Statistics

Technical Skills
Python, SQL, Tableau
""".strip()


SAMPLE_JOB_DESCRIPTION = """
Data Analyst

Required qualifications:
- Python and SQL skills.
- Dashboard development.
- Forecasting experience.
- AWS cloud services experience.
""".strip()


def sample_report():
    return {
        "paragraphs": [
            {
                "text": (
                    "I am writing to express my interest "
                    "in the Data Analyst position. I am "
                    "particularly interested in applying analytical "
                    "methods to business decision-making."
                ),
                "resume_evidence": [],
            },
            {
                "text": (
                    "My experience includes developing Python "
                    "dashboards for monthly business reporting "
                    "and building forecasting models that reduced "
                    "forecast error by 12%. These experiences "
                    "align with the role's emphasis on dashboard "
                    "development and forecasting."
                ),
                "resume_evidence": [
                    ("Built Python dashboards for " "monthly business reporting."),
                    (
                        "Developed forecasting models "
                        "that reduced forecast error by 12%."
                    ),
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
        "review_notes": [
            (
                "AWS experience is not documented in the "
                "resume and has not been claimed in the letter."
            ),
        ],
    }


def test_build_request():
    request = build_cover_letter_request(
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
        tone="confident",
    )

    payload = json.loads(request)

    assert payload["resume"] == SAMPLE_RESUME

    assert payload["target_job_description"] == SAMPLE_JOB_DESCRIPTION

    assert payload["writing_tone"] == "confident"


@pytest.mark.parametrize(
    "resume, job_description",
    [
        ("", SAMPLE_JOB_DESCRIPTION),
        (SAMPLE_RESUME, "   "),
    ],
)
def test_missing_inputs_rejected(
    resume,
    job_description,
):
    with pytest.raises(ValueError):
        build_cover_letter_request(
            resume,
            job_description,
        )


def test_unsupported_tone_rejected():
    with pytest.raises(ValueError):
        build_cover_letter_request(
            SAMPLE_RESUME,
            SAMPLE_JOB_DESCRIPTION,
            tone="unsupported",
        )


def test_valid_report():
    report = validate_cover_letter(
        json.dumps(sample_report()),
        SAMPLE_RESUME,
    )

    assert isinstance(
        report,
        CoverLetterReport,
    )

    assert len(report.paragraphs) == 3

    assert "12%" in report.paragraphs[1].text


def test_document_whitespace_normalized():
    resume = SAMPLE_RESUME.replace(
        "monthly business reporting",
        "monthly\nbusiness reporting",
    )

    report = validate_cover_letter(
        json.dumps(sample_report()),
        resume,
    )

    assert len(report.paragraphs) == 3


def test_unsupported_evidence_rejected():
    report = sample_report()

    report["paragraphs"][1]["resume_evidence"].append("Managed AWS infrastructure.")

    with pytest.raises(
        ValueError,
        match="not found",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_middle_paragraph_requires_evidence():
    report = sample_report()

    report["paragraphs"][1]["resume_evidence"] = []

    with pytest.raises(
        ValueError,
        match="require supporting",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


@pytest.mark.parametrize(
    "replacement",
    [
        "25%",
        "90%",
    ],
)
def test_changed_achievement_rejected(replacement):
    report = sample_report()

    report["paragraphs"][1]["text"] = report["paragraphs"][1]["text"].replace(
        "12%",
        replacement,
    )

    with pytest.raises(
        ValueError,
        match="unsupported numerical",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_missing_required_field_rejected():
    report = sample_report()

    del report["review_notes"]

    with pytest.raises(ValidationError):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_insufficient_paragraphs_rejected():
    report = sample_report()

    report["paragraphs"] = report["paragraphs"][:2]

    with pytest.raises(ValidationError):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_word_limit_enforced():
    report = sample_report()

    report["paragraphs"][0]["text"] = ("word " * 326).strip()

    with pytest.raises(
        ValueError,
        match="word limit",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_character_limit_enforced():
    report = sample_report()

    report["paragraphs"][0]["text"] = "x" * 2401

    with pytest.raises(
        ValueError,
        match="character limit",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_multiline_paragraph_rejected():
    report = sample_report()

    report["paragraphs"][0]["text"] = "First paragraph.\nSecond paragraph."

    with pytest.raises(
        ValueError,
        match="single paragraph",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )


def test_partial_word_evidence_rejected():
    report = sample_report()

    report["paragraphs"][1]["resume_evidence"].append("ython")

    with pytest.raises(
        ValueError,
        match="not found",
    ):
        validate_cover_letter(
            json.dumps(report),
            SAMPLE_RESUME,
        )
