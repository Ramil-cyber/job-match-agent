"""Fictional resume optimization demonstration and offline evaluation."""

import json

from .resume_optimization import (
    ResumeOptimizationReport,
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
        "experience. Strengthen the description of achievements "
        "and clarify the business impact."
    ),
    "strengths": [
        "Demonstrated Python and SQL skills.",
        "Relevant dashboard development experience.",
        "Quantified forecasting improvement of 12%.",
    ],
    "recommended_improvements": [
        "Use stronger action verbs.",
        "Clarify the audience and purpose of dashboards.",
        "Explain the business context of forecasting results.",
        "Highlight relevant technical skills.",
    ],
    "bullet_rewrites": [
        {
            "original": ("Built Python dashboards for monthly business reporting."),
            "improved": (
                "Developed Python dashboards to support " "monthly business reporting."
            ),
            "explanation": (
                "Uses professional, action-oriented wording "
                "while preserving the original experience."
            ),
        },
        {
            "original": (
                "Developed forecasting models that reduced " "forecast error by 12%."
            ),
            "improved": (
                "Reduced forecast error by 12% through "
                "the development of forecasting models."
            ),
            "explanation": (
                "Highlights the measurable result without "
                "changing the original achievement."
            ),
        },
    ],
    "keyword_gaps": [
        "AWS cloud services experience is not found in the resume.",
    ],
    "clarification_questions": [
        "Who used the dashboards?",
        "Which forecasting methods were implemented?",
        "Do you have AWS experience that is not currently listed?",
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

    expected_originals = {
        "Built Python dashboards for monthly business reporting.",
        ("Developed forecasting models that reduced " "forecast error by 12%."),
    }

    actual_originals = {rewrite.original for rewrite in rewrites}

    return {
        "Original evidence is present": (
            bool(rewrites)
            and all(rewrite.original in SAMPLE_RESUME for rewrite in rewrites)
        ),
        "Both expected bullets are represented": (
            len(rewrites) == 2 and actual_originals == expected_originals
        ),
        "Documented 12% achievement is preserved": any(
            rewrite.original.startswith("Developed forecasting models")
            and "12%" in rewrite.improved
            for rewrite in rewrites
        ),
        "AWS identified as a gap, not an existing skill": (
            any("aws" in gap.lower() for gap in report.keyword_gaps)
            and all("aws" not in rewrite.improved.lower() for rewrite in rewrites)
        ),
    }
