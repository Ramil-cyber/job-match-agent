"""Tests for the interview preparation engine."""

import json

import pytest
from pydantic import ValidationError

from job_match_agent.interview_preparation import (
    InterviewPreparationReport,
    build_interview_preparation_request,
    validate_interview_preparation,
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
- Communication skills.
""".strip()


def sample_report():
    """Return a valid fictional interview preparation report."""

    return {
        "overall_guidance": (
            "Prepare examples of your analytics and forecasting "
            "experience, and clarify your cloud experience."
        ),
        "questions": [
            {
                "category": "technical",
                "question": ("How have you used Python in your work?"),
                "why_asked": ("The position requires practical Python skills."),
                "answer_mode": "experience",
                "suggested_answer": (
                    "I built Python dashboards for monthly " "business reporting."
                ),
                "resume_evidence": ["Built Python dashboards for monthly reporting."],
                "preparation_tip": ("Prepare to explain your dashboard workflow."),
                "star_framework": None,
            },
            {
                "category": "technical",
                "question": ("How would you evaluate a forecasting model?"),
                "why_asked": ("The interviewer wants to assess forecasting knowledge."),
                "answer_mode": "conceptual",
                "suggested_answer": (
                    "I would use a time-based validation approach "
                    "and compare prediction errors using appropriate "
                    "forecasting evaluation metrics."
                ),
                "resume_evidence": [],
                "preparation_tip": ("Review MAE, RMSE, and time-series validation."),
                "star_framework": None,
            },
            {
                "category": "behavioral",
                "question": ("Tell me about an analytical improvement you achieved."),
                "why_asked": ("The interviewer wants to understand your impact."),
                "answer_mode": "experience",
                "suggested_answer": (
                    "I developed forecasting models that reduced "
                    "forecast error by 12%."
                ),
                "resume_evidence": [
                    "Developed forecasting models that reduced "
                    "forecast error by 12%."
                ],
                "preparation_tip": (
                    "Verify the methods, baseline, and evaluation process "
                    "before discussing additional details."
                ),
                "star_framework": {
                    "situation": "A forecasting improvement was needed.",
                    "task": "Improve forecasting performance.",
                    "action": "Developed forecasting models.",
                    "result": "Reduced forecast error by 12%.",
                },
            },
            {
                "category": "behavioral",
                "question": ("Describe a challenging stakeholder interaction."),
                "why_asked": ("The interviewer wants to assess communication skills."),
                "answer_mode": "clarification",
                "suggested_answer": (
                    "Prepare a real example of a stakeholder interaction "
                    "and explain the situation, your actions, and the result."
                ),
                "resume_evidence": [],
                "preparation_tip": ("Identify a genuine example before the interview."),
                "star_framework": None,
            },
            {
                "category": "hr",
                "question": ("Why are you interested in this Data Analyst role?"),
                "why_asked": ("The interviewer wants to understand your motivation."),
                "answer_mode": "clarification",
                "suggested_answer": (
                    "Explain your genuine interest in the role and "
                    "connect it with your analytics background."
                ),
                "resume_evidence": ["Data Analyst at Example Analytics."],
                "preparation_tip": ("Research the employer before the interview."),
                "star_framework": None,
            },
            {
                "category": "skill_gap",
                "question": ("What experience do you have with AWS?"),
                "why_asked": ("AWS experience is listed in the job requirements."),
                "answer_mode": "clarification",
                "suggested_answer": (
                    "Clarify whether you have AWS experience. "
                    "If not, explain your current knowledge and "
                    "what you are learning without claiming experience."
                ),
                "resume_evidence": [],
                "preparation_tip": (
                    "Review relevant AWS services and identify "
                    "any genuine cloud-related experience."
                ),
                "star_framework": None,
            },
        ],
        "preparation_recommendations": [
            "Review your Python dashboard experience.",
            "Prepare a truthful forecasting example.",
            "Clarify your AWS knowledge and experience.",
        ],
    }


def validate_sample(report):
    return validate_interview_preparation(
        json.dumps(report),
        SAMPLE_RESUME,
    )


def test_valid_report():
    report = validate_sample(sample_report())

    assert isinstance(
        report,
        InterviewPreparationReport,
    )

    assert len(report.questions) == 6


def test_build_request():
    request = build_interview_preparation_request(
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
    )

    payload = json.loads(request)

    assert payload["resume"] == SAMPLE_RESUME

    assert payload["target_job_description"] == SAMPLE_JOB_DESCRIPTION


@pytest.mark.parametrize(
    "resume,job_description",
    [
        ("", SAMPLE_JOB_DESCRIPTION),
        (SAMPLE_RESUME, ""),
    ],
)
def test_missing_required_input(resume, job_description):
    with pytest.raises(ValueError):
        build_interview_preparation_request(
            resume,
            job_description,
        )


def test_invalid_report_structure():
    report = sample_report()

    del report["overall_guidance"]

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_unexpected_report_field():
    report = sample_report()

    report["unexpected_field"] = "Invalid"

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_incorrect_question_count():
    report = sample_report()

    report["questions"].pop()

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_invalid_category():
    report = sample_report()

    report["questions"][0]["category"] = "unknown"

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_incorrect_category_distribution():
    report = sample_report()

    report["questions"][0]["category"] = "hr"

    with pytest.raises(
        ValueError,
        match="category distribution",
    ):
        validate_sample(report)


def test_duplicate_questions():
    report = sample_report()

    report["questions"][1]["question"] = (
        report["questions"][0]["question"].upper().replace("?", "!")
    )

    with pytest.raises(
        ValueError,
        match="Duplicate interview questions",
    ):
        validate_sample(report)


def test_unsupported_resume_evidence():
    report = sample_report()

    report["questions"][0]["resume_evidence"] = [
        "Deployed machine learning models on AWS."
    ]

    with pytest.raises(
        ValueError,
        match="not found",
    ):
        validate_sample(report)


def test_partial_word_evidence_is_rejected():
    report = sample_report()

    report["questions"][0]["resume_evidence"] = ["Pyth"]

    with pytest.raises(
        ValueError,
        match="not found",
    ):
        validate_sample(report)


def test_experience_requires_evidence():
    report = sample_report()

    report["questions"][0]["resume_evidence"] = []

    with pytest.raises(
        ValueError,
        match="require resume evidence",
    ):
        validate_sample(report)


def test_conceptual_answer_cannot_claim_resume_evidence():
    report = sample_report()

    report["questions"][1]["resume_evidence"] = [
        "Built Python dashboards for monthly reporting."
    ]

    with pytest.raises(
        ValueError,
        match="Conceptual answers",
    ):
        validate_sample(report)


def test_invalid_answer_mode():
    report = sample_report()

    report["questions"][0]["answer_mode"] = "invented"

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_changed_numerical_achievement():
    report = sample_report()

    report["questions"][2]["suggested_answer"] = "Reduced forecast error by 25%."

    with pytest.raises(
        ValueError,
        match="unsupported numerical claims",
    ):
        validate_sample(report)


def test_changed_star_result():
    report = sample_report()

    report["questions"][2]["star_framework"][
        "result"
    ] = "Reduced forecast error by 40%."

    with pytest.raises(
        ValueError,
        match="unsupported numerical claims",
    ):
        validate_sample(report)


def test_star_framework_not_allowed_for_technical_question():
    report = sample_report()

    report["questions"][0]["star_framework"] = report["questions"][2]["star_framework"]

    with pytest.raises(
        ValueError,
        match="STAR frameworks",
    ):
        validate_sample(report)


def test_star_framework_not_allowed_for_clarification():
    report = sample_report()

    report["questions"][3]["star_framework"] = report["questions"][2]["star_framework"]

    with pytest.raises(
        ValueError,
        match="STAR frameworks",
    ):
        validate_sample(report)


def test_behavioral_answer_without_star_is_accepted():
    report = sample_report()

    report["questions"][2]["star_framework"] = None

    validated = validate_sample(report)

    assert validated.questions[2].star_framework is None


def test_evidence_whitespace_normalization():
    report = sample_report()

    report["questions"][0]["resume_evidence"] = [
        "Built Python dashboards\nfor monthly reporting."
    ]

    validated = validate_sample(report)

    assert len(validated.questions) == 6


def test_empty_suggested_answer():
    report = sample_report()

    report["questions"][0]["suggested_answer"] = " "

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_empty_source_resume():
    with pytest.raises(
        ValueError,
        match="Resume text is required",
    ):
        validate_interview_preparation(
            json.dumps(sample_report()),
            "",
        )
