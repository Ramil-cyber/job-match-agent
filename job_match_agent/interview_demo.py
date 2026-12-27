"""Fictional interview demonstration and offline quality evaluation."""

import json

from collections import Counter

from .interview_preparation import (
    EXPECTED_CATEGORY_COUNTS,
    InterviewPreparationReport,
    normalize_whitespace,
    validate_interview_preparation,
)

SAMPLE_RESUME = """
Candidate: Alex Morgan

Professional Experience
Data Analyst | Example Analytics

- Built Python dashboards for monthly business reporting.
- Monthly sales forecasts had high prediction errors.
- Assigned to improve sales forecasting accuracy.
- Developed forecasting models that reduced forecast error by 12%.
- Presented analytical findings to business stakeholders.

Education
Bachelor of Science in Statistics

Technical Skills
Python, SQL, Tableau
""".strip()


SAMPLE_JOB_DESCRIPTION = """
Position: Data Analyst
Company: Cedar Retail

Required qualifications:
- Experience with Python and SQL.
- Dashboard development and data visualization.
- Forecasting and statistical analysis.
- Experience with AWS cloud services.
- Strong stakeholder communication skills.

Responsibilities:
- Develop analytical dashboards.
- Evaluate forecasting models.
- Communicate insights to business teams.
- Support data-driven business decisions.
""".strip()


SAMPLE_REPORT = {
    "overall_guidance": (
        "Focus on your documented dashboard development, forecasting, "
        "and stakeholder communication experience. Prepare technical "
        "explanations and clarify your cloud experience honestly."
    ),
    "questions": [
        {
            "category": "technical",
            "question": ("How have you used Python to support business reporting?"),
            "why_asked": (
                "The role requires Python programming and dashboard "
                "development skills."
            ),
            "answer_mode": "experience",
            "suggested_answer": (
                "In my Data Analyst role at Example Analytics, "
                "I built Python dashboards for monthly business reporting. "
                "This experience is directly relevant to the dashboard "
                "development responsibilities of this position."
            ),
            "resume_evidence": [
                "Data Analyst | Example Analytics",
                "Built Python dashboards for monthly business reporting.",
            ],
            "preparation_tip": (
                "Prepare to explain your actual data sources, Python "
                "libraries, dashboard design, and reporting workflow."
            ),
            "star_framework": None,
        },
        {
            "category": "technical",
            "question": (
                "How would you evaluate the performance of a forecasting model?"
            ),
            "why_asked": (
                "The interviewer wants to assess your understanding "
                "of forecasting and model evaluation."
            ),
            "answer_mode": "conceptual",
            "suggested_answer": (
                "I would first establish a baseline model and use "
                "time-based validation to preserve chronological order. "
                "Then I would compare appropriate error metrics, such as "
                "MAE and RMSE, and examine how performance varies across "
                "different forecasting periods. I would also consider "
                "whether the model produces useful business predictions."
            ),
            "resume_evidence": [],
            "preparation_tip": (
                "Review forecasting metrics, temporal validation, "
                "baseline models, and data leakage."
            ),
            "star_framework": None,
        },
        {
            "category": "behavioral",
            "question": ("Tell me about a time you improved an analytical process."),
            "why_asked": (
                "The interviewer wants evidence of problem-solving "
                "ability and measurable analytical impact."
            ),
            "answer_mode": "experience",
            "suggested_answer": (
                "At Example Analytics, monthly sales forecasts had "
                "high prediction errors. I was assigned to improve "
                "forecasting accuracy. I developed forecasting models, "
                "which reduced forecast error by 12%. This experience "
                "demonstrates my ability to address an analytical "
                "problem and deliver a measurable improvement."
            ),
            "resume_evidence": [
                "Data Analyst | Example Analytics",
                "Monthly sales forecasts had high prediction errors.",
                "Assigned to improve sales forecasting accuracy.",
                ("Developed forecasting models that reduced " "forecast error by 12%."),
            ],
            "preparation_tip": (
                "Be ready to explain the actual baseline, modeling "
                "approach, evaluation period, and calculation of the "
                "documented improvement."
            ),
            "star_framework": {
                "situation": ("Monthly sales forecasts had high prediction errors."),
                "task": ("Improve sales forecasting accuracy."),
                "action": ("Developed forecasting models."),
                "result": ("Reduced forecast error by 12%."),
            },
        },
        {
            "category": "behavioral",
            "question": (
                "Describe a time you communicated analytical findings "
                "to business stakeholders."
            ),
            "why_asked": (
                "The role requires communicating technical results "
                "to business audiences."
            ),
            "answer_mode": "experience",
            "suggested_answer": (
                "As a Data Analyst at Example Analytics, I presented "
                "analytical findings to business stakeholders. "
                "For this question, I would select a real presentation "
                "and explain the audience, analytical findings, and "
                "business decisions involved."
            ),
            "resume_evidence": [
                "Data Analyst | Example Analytics",
                "Presented analytical findings to business stakeholders.",
            ],
            "preparation_tip": (
                "Identify the actual presentation, audience, "
                "communication challenge, and outcome before "
                "constructing a complete STAR response."
            ),
            # The resume does not document the complete situation,
            # task, action, and result for this experience.
            "star_framework": None,
        },
        {
            "category": "hr",
            "question": ("Why are you interested in this Data Analyst position?"),
            "why_asked": (
                "The employer wants to understand your career "
                "motivation and alignment with the role."
            ),
            "answer_mode": "clarification",
            "suggested_answer": (
                "Connect your genuine career interests with the "
                "position's dashboard, forecasting, and analytical "
                "responsibilities. Explain why these responsibilities "
                "appeal to you and how they relate to your professional "
                "background. Add your own reasons for applying to "
                "Cedar Retail."
            ),
            "resume_evidence": [
                "Built Python dashboards for monthly business reporting.",
            ],
            "preparation_tip": (
                "Research the employer and prepare genuine reasons "
                "for your interest in the position."
            ),
            "star_framework": None,
        },
        {
            "category": "skill_gap",
            "question": ("What experience do you have with AWS cloud services?"),
            "why_asked": (
                "AWS cloud experience is included in the required " "qualifications."
            ),
            "answer_mode": "clarification",
            "suggested_answer": (
                "AWS experience is not documented in the resume. "
                "Clarify whether you have relevant cloud experience "
                "that was omitted. If you do not have practical AWS "
                "experience, explain your actual technical knowledge "
                "and learning activities without claiming unsupported "
                "professional experience."
            ),
            "resume_evidence": [],
            "preparation_tip": (
                "Review relevant AWS data services and prepare an "
                "honest explanation of your current experience."
            ),
            "star_framework": None,
        },
    ],
    "preparation_recommendations": [
        "Review Python dashboard development and SQL fundamentals.",
        "Practice forecasting evaluation and time-based validation.",
        "Prepare a complete STAR example using documented achievements.",
        "Research Cedar Retail and clarify your genuine motivation.",
        "Review AWS knowledge without overstating your experience.",
    ],
}


def load_saved_interview_example() -> InterviewPreparationReport:
    """Load and validate a manually authored fictional report."""

    return validate_interview_preparation(
        json.dumps(
            SAMPLE_REPORT,
            ensure_ascii=False,
        ),
        SAMPLE_RESUME,
    )


def evaluate_saved_interview_example(
    report: InterviewPreparationReport,
) -> dict[str, bool]:
    """Evaluate selected properties of the fictional example."""

    try:
        validate_interview_preparation(
            report.model_dump_json(),
            SAMPLE_RESUME,
        )

        valid_report = True

    except ValueError:
        valid_report = False

    categories = Counter(item.category for item in report.questions)

    dashboard_evidence = any(
        item.category == "technical"
        and item.answer_mode == "experience"
        and any(
            "Built Python dashboards for monthly business reporting."
            == normalize_whitespace(evidence)
            for evidence in item.resume_evidence
        )
        for item in report.questions
    )

    forecasting_questions = [
        item
        for item in report.questions
        if item.category == "behavioral"
        and item.answer_mode == "experience"
        and any(
            "forecast error by 12%" in evidence for evidence in item.resume_evidence
        )
    ]

    achievement_preserved = (
        len(forecasting_questions) == 1
        and "12%" in forecasting_questions[0].suggested_answer
    )

    supported_star = any(
        item.star_framework is not None
        and item.star_framework.situation
        == "Monthly sales forecasts had high prediction errors."
        and item.star_framework.task == "Improve sales forecasting accuracy."
        and item.star_framework.action == "Developed forecasting models."
        and item.star_framework.result == "Reduced forecast error by 12%."
        for item in forecasting_questions
    )

    conceptual_answer = any(
        item.category == "technical"
        and item.answer_mode == "conceptual"
        and not item.resume_evidence
        and item.star_framework is None
        for item in report.questions
    )

    aws_clarification = any(
        item.category == "skill_gap"
        and "aws" in item.question.casefold()
        and item.answer_mode == "clarification"
        and not item.resume_evidence
        and "not documented" in item.suggested_answer.casefold()
        for item in report.questions
    )

    return {
        "Report structure and source evidence are valid": valid_report,
        "Required interview categories are present": (
            categories == EXPECTED_CATEGORY_COUNTS
        ),
        "Documented dashboard experience is represented": (dashboard_evidence),
        "Documented 12% achievement is preserved": (achievement_preserved),
        "Forecasting STAR example matches expected evidence": (supported_star),
        "A conceptual technical answer is provided": (conceptual_answer),
        "AWS is addressed as a clarification question": (aws_clarification),
    }
