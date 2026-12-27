"""Fictional resume optimization demonstration and offline evaluation."""

import json

from .resume_optimization import (
    ResumeOptimizationReport,
    is_meaningful_rewrite,
    validate_resume_optimization,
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
- Experience with Python and SQL.
- Dashboard development and forecasting experience.
- Experience with AWS cloud services.

Preferred qualifications:
- Ability to communicate analytical findings.
""".strip()


SAMPLE_REPORT = {
    "overall_feedback": (
        "The resume demonstrates relevant analytics and forecasting "
        "experience. Prioritize measurable results and provide "
        "additional business context where supported."
    ),
    "strengths": [
        "Relevant Python dashboard development experience.",
        "SQL and Tableau are listed as technical skills.",
        "Quantified forecasting improvement of 12%.",
        (
            "The dashboard bullet is concise and action-oriented. "
            "Retain it until additional supporting details are available."
        ),
    ],
    "recommended_improvements": [
        "Lead with measurable achievements where appropriate.",
        "Clarify the audience and purpose of the dashboards.",
        "Explain the forecasting methodology and business context.",
        "Describe how SQL was applied, if supported by actual experience.",
    ],
    "bullet_rewrites": [
        {
            "original": (
                "Developed forecasting models that reduced " "forecast error by 12%."
            ),
            "improved": (
                "Reduced forecast error by 12% through "
                "the development of forecasting models."
            ),
            "explanation": (
                "Prioritizes the quantified achievement before "
                "describing the methodology, making the result "
                "immediately visible."
            ),
        },
    ],
    "keyword_gaps": [
        "AWS cloud services experience is not found in the resume.",
    ],
    "clarification_questions": [
        "Who used the dashboards and what decisions did they support?",
        "Which forecasting methods were implemented?",
        "Was SQL used in the Data Analyst role?",
        "Do you have actual AWS experience that is not currently listed?",
    ],
}


def load_saved_resume_example() -> ResumeOptimizationReport:
    """Load and validate a manually authored fictional report."""

    return validate_resume_optimization(
        json.dumps(SAMPLE_REPORT),
        SAMPLE_RESUME,
    )


def evaluate_saved_resume_example(
    report: ResumeOptimizationReport,
) -> dict[str, bool]:
    """Evaluate expected properties of this fictional example."""

    rewrites = report.bullet_rewrites

    expected_original = (
        "Developed forecasting models that reduced " "forecast error by 12%."
    )

    return {
        "Original evidence is present": (
            bool(rewrites)
            and all(rewrite.original in SAMPLE_RESUME for rewrite in rewrites)
        ),
        "Only the expected meaningful rewrite is present": (
            len(rewrites) == 1
            and rewrites[0].original == expected_original
            and is_meaningful_rewrite(
                rewrites[0].original,
                rewrites[0].improved,
            )
        ),
        "Documented 12% achievement is preserved": any(
            rewrite.original == expected_original
            and "12%" in rewrite.improved
            and is_meaningful_rewrite(
                rewrite.original,
                rewrite.improved,
            )
            for rewrite in rewrites
        ),
        "AWS identified as a gap, not an existing skill": (
            any("aws" in gap.lower() for gap in report.keyword_gaps)
            and all("aws" not in rewrite.improved.lower() for rewrite in rewrites)
        ),
    }
