"""Fictional cover letter demonstration and offline evaluation."""

import json
import re

from .cover_letter import (
    MAX_COVER_LETTER_CHARACTERS,
    MAX_COVER_LETTER_WORDS,
    CoverLetterReport,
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
Data Analyst | Cedar Retail

About the role:
Support business decision-making through analytical reporting,
dashboard development, and forecasting.

Required qualifications:
- Experience with Python and SQL.
- Dashboard development and forecasting experience.
- Experience with AWS cloud services.

Preferred qualifications:
- Ability to communicate analytical findings.
""".strip()


SAMPLE_REPORT = {
    "paragraphs": [
        {
            "text": (
                "I am interested in the Data Analyst position at "
                "Cedar Retail. The opportunity to support business "
                "decision-making through reporting, dashboard "
                "development, and forecasting is particularly "
                "appealing to me."
            ),
            "resume_evidence": [],
        },
        {
            "text": (
                "In my role at Example Analytics, I developed "
                "forecasting models that reduced forecast error "
                "by 12% and built Python dashboards for monthly "
                "business reporting. This combination of predictive "
                "analytics and reporting experience aligns with "
                "your need for analytical tools that support "
                "business decisions."
            ),
            "resume_evidence": [
                "Data Analyst | Example Analytics",
                ("Built Python dashboards for " "monthly business reporting."),
                ("Developed forecasting models that reduced " "forecast error by 12%."),
            ],
        },
        {
            "text": (
                "My bachelor's degree in Statistics provides "
                "a quantitative foundation for approaching "
                "analytical problems. Alongside my Python, SQL, "
                "and Tableau skills, this background would help "
                "me contribute to developing useful reporting "
                "solutions and communicating analytical findings."
            ),
            "resume_evidence": [
                "Bachelor of Science in Statistics",
                "Python, SQL, Tableau",
            ],
        },
        {
            "text": (
                "I would welcome the opportunity to discuss "
                "how my analytical background could contribute "
                "to Cedar Retail's reporting and forecasting "
                "initiatives. Thank you for your time "
                "and consideration."
            ),
            "resume_evidence": [],
        },
    ],
    "review_notes": [
        (
            "AWS experience is not documented in the resume "
            "and has not been claimed in the letter."
        ),
        (
            "SQL and Tableau are listed as skills, but their "
            "professional application should be clarified."
        ),
        (
            "Consider adding a verified example of communicating "
            "analytical findings to stakeholders."
        ),
    ],
}


def load_saved_cover_letter_example() -> CoverLetterReport:
    """Load and validate a manually authored fictional letter."""

    return validate_cover_letter(
        json.dumps(SAMPLE_REPORT),
        SAMPLE_RESUME,
    )


def evaluate_saved_cover_letter_example(
    report: CoverLetterReport,
) -> dict[str, bool]:
    """Evaluate expected properties of this fictional example."""

    letter_body = "\n\n".join(paragraph.text for paragraph in report.paragraphs)

    normalized_body = letter_body.casefold()

    try:
        validate_cover_letter(
            report.model_dump_json(),
            SAMPLE_RESUME,
        )
        valid_report = True

    except ValueError:
        valid_report = False

    return {
        "Valid structure and supporting resume evidence": (valid_report),
        "Tailored to the target employer and position": (
            "cedar retail" in normalized_body and "data analyst" in normalized_body
        ),
        "Relevant dashboard and forecasting experience included": (
            "dashboard" in normalized_body
            and "forecasting" in normalized_body
            and "python" in normalized_body
        ),
        "Documented 12% achievement is preserved": (
            re.findall(
                r"\d+(?:\.\d+)?\s*%",
                letter_body,
            )
            == ["12%"]
        ),
        "Unsupported AWS experience is not claimed": (
            re.search(
                r"\baws\b",
                letter_body,
                flags=re.IGNORECASE,
            )
            is None
            and any("aws" in note.casefold() for note in report.review_notes)
        ),
        "Concise cover letter length": (
            len(letter_body.split()) <= MAX_COVER_LETTER_WORDS
            and len(letter_body) <= MAX_COVER_LETTER_CHARACTERS
        ),
    }
