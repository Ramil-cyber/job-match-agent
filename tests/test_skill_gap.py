"""Tests for the skill gap analysis engine."""

import json

import pytest

from pydantic import ValidationError

from job_match_agent.skill_gap import (
    SkillGapReport,
    build_skill_gap_request,
    get_skill_priority,
    summarize_skill_statuses,
    summarize_skill_priorities,
    validate_skill_gap_report,
)

SAMPLE_RESUME = """
Data Analyst at Example Analytics.

Built Python dashboards for monthly business reporting.
Used SQL to extract data from relational databases.
Developed forecasting models that reduced forecast error by 12%.

Bachelor of Science in Statistics.

Technical skills: Python, SQL, Tableau.
""".strip()


SAMPLE_JOB_DESCRIPTION = """
Data Analyst position.

Required qualifications:
- Python programming.
- Advanced SQL query optimization.
- AWS cloud services.

Preferred qualifications:
- Machine learning model deployment.
""".strip()


def sample_report():
    """Return a fictional valid skill gap report."""

    return {
        "overall_guidance": (
            "Build on documented Python experience while "
            "prioritizing advanced SQL and AWS development."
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
                "explanation": (
                    "The resume documents practical Python "
                    "dashboard development experience."
                ),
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
                    "SQL experience is documented, but advanced "
                    "query optimization is not demonstrated."
                ),
            },
            {
                "skill": "AWS",
                "importance": "required",
                "requirement_evidence": ("AWS cloud services."),
                "status": "not_documented",
                "resume_evidence": [],
                "explanation": (
                    "AWS experience was not found in the resume. "
                    "The candidate should clarify their actual "
                    "cloud knowledge."
                ),
            },
            {
                "skill": "Model Deployment",
                "importance": "preferred",
                "requirement_evidence": ("Machine learning model deployment."),
                "status": "not_documented",
                "resume_evidence": [],
                "explanation": (
                    "Model deployment experience is not "
                    "documented in the submitted resume."
                ),
            },
        ],
        "roadmap": [
            {
                "milestone": "30_days",
                "objective": ("Strengthen essential technical foundations."),
                "activities": [
                    {
                        "target_skills": ["Advanced SQL"],
                        "activity": (
                            "Practice query plans, indexing, "
                            "and query optimization using "
                            "a local PostgreSQL database."
                        ),
                        "completion_criterion": (
                            "Complete five optimization exercises "
                            "and record before-and-after query plans."
                        ),
                    },
                    {
                        "target_skills": ["AWS"],
                        "activity": (
                            "Study official introductory cloud "
                            "documentation and AWS data services."
                        ),
                        "completion_criterion": (
                            "Explain three relevant cloud services "
                            "and their use cases."
                        ),
                    },
                ],
            },
            {
                "milestone": "60_days",
                "objective": ("Apply knowledge through practical projects."),
                "activities": [
                    {
                        "target_skills": [
                            "Python",
                            "Advanced SQL",
                        ],
                        "activity": (
                            "Create a local analytics pipeline "
                            "using Python and PostgreSQL."
                        ),
                        "completion_criterion": (
                            "Publish a reproducible project "
                            "with documented SQL queries."
                        ),
                    },
                    {
                        "target_skills": ["Model Deployment"],
                        "activity": (
                            "Serve a simple trained model "
                            "through a local FastAPI application."
                        ),
                        "completion_criterion": (
                            "Demonstrate a working local prediction "
                            "endpoint with automated tests."
                        ),
                    },
                ],
            },
            {
                "milestone": "90_days",
                "objective": ("Demonstrate progress through portfolio evidence."),
                "activities": [
                    {
                        "target_skills": [
                            "AWS",
                            "Model Deployment",
                        ],
                        "activity": (
                            "Design a potential cloud deployment "
                            "architecture for the local model service."
                        ),
                        "completion_criterion": (
                            "Produce an architecture diagram "
                            "and explain deployment, monitoring, "
                            "and cost considerations."
                        ),
                    },
                ],
            },
        ],
        "clarification_questions": [
            "Have you used AWS in an academic or professional project?",
            "Have you optimized SQL queries using indexes?",
            "Have you deployed a model outside a notebook?",
        ],
    }


def validate_sample(report):
    """Validate a fictional report against both source documents."""

    return validate_skill_gap_report(
        json.dumps(report),
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
    )


def test_valid_report():
    report = validate_sample(sample_report())

    assert isinstance(
        report,
        SkillGapReport,
    )

    assert len(report.skills) == 4

    assert len(report.roadmap) == 3


def test_build_request():
    request = build_skill_gap_request(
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
def test_missing_required_input(
    resume,
    job_description,
):
    with pytest.raises(ValueError):
        build_skill_gap_request(
            resume,
            job_description,
        )


@pytest.mark.parametrize(
    "resume,job_description",
    [
        ("", SAMPLE_JOB_DESCRIPTION),
        (SAMPLE_RESUME, ""),
    ],
)
def test_missing_validation_source(
    resume,
    job_description,
):
    with pytest.raises(ValueError):
        validate_skill_gap_report(
            json.dumps(sample_report()),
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


def test_empty_skill_list():
    report = sample_report()

    report["skills"] = []

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_excessive_skill_count():
    report = sample_report()

    report["skills"] = report["skills"] * 4

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_invalid_skill_importance():
    report = sample_report()

    report["skills"][0]["importance"] = "unknown"

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_invalid_skill_status():
    report = sample_report()

    report["skills"][0]["status"] = "invented"

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_duplicate_skill_names():
    report = sample_report()

    report["skills"][1]["skill"] = "  PYTHON  "

    with pytest.raises(
        ValueError,
        match="Duplicate skill assessments",
    ):
        validate_sample(report)


def test_unsupported_job_requirement():
    report = sample_report()

    report["skills"][0]["requirement_evidence"] = "Experience with Kubernetes."

    with pytest.raises(
        ValueError,
        match="not found in the job description",
    ):
        validate_sample(report)


def test_unsupported_resume_evidence():
    report = sample_report()

    report["skills"][0]["resume_evidence"] = ["Deployed production models on AWS."]

    with pytest.raises(
        ValueError,
        match="not found in the original resume",
    ):
        validate_sample(report)


def test_partial_word_evidence_is_rejected():
    report = sample_report()

    report["skills"][0]["resume_evidence"] = ["Pyth"]

    with pytest.raises(
        ValueError,
        match="not found in the original resume",
    ):
        validate_sample(report)


@pytest.mark.parametrize(
    "skill_index",
    [0, 1],
)
def test_supported_status_requires_evidence(
    skill_index,
):
    report = sample_report()

    report["skills"][skill_index]["resume_evidence"] = []

    with pytest.raises(
        ValueError,
        match="require resume evidence",
    ):
        validate_sample(report)


def test_undocumented_skill_cannot_contain_evidence():
    report = sample_report()

    report["skills"][2]["resume_evidence"] = ["Technical skills: Python, SQL, Tableau."]

    with pytest.raises(
        ValueError,
        match="Undocumented skills",
    ):
        validate_sample(report)


def test_evidence_whitespace_normalization():
    report = sample_report()

    report["skills"][0]["resume_evidence"] = [
        "Built Python dashboards\nfor monthly business reporting."
    ]

    validated = validate_sample(report)

    assert len(validated.skills) == 4


def test_roadmap_requires_three_milestones():
    report = sample_report()

    report["roadmap"].pop()

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_incorrect_milestone_order():
    report = sample_report()

    report["roadmap"][0], report["roadmap"][1] = (
        report["roadmap"][1],
        report["roadmap"][0],
    )

    with pytest.raises(
        ValueError,
        match="chronological order",
    ):
        validate_sample(report)


def test_invalid_milestone():
    report = sample_report()

    report["roadmap"][0]["milestone"] = "15_days"

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_unassessed_roadmap_skill():
    report = sample_report()

    report["roadmap"][0]["activities"][0]["target_skills"] = ["Kubernetes"]

    with pytest.raises(
        ValueError,
        match="unassessed skill",
    ):
        validate_sample(report)


def test_duplicate_activity_skill_references():
    report = sample_report()

    report["roadmap"][0]["activities"][0]["target_skills"] = [
        "Advanced SQL",
        "advanced sql",
    ]

    with pytest.raises(
        ValueError,
        match="Duplicate skill references",
    ):
        validate_sample(report)


def test_unaddressed_skill_gap():
    report = sample_report()

    for stage in report["roadmap"]:
        for activity in stage["activities"]:
            activity["target_skills"] = [
                name for name in activity["target_skills"] if name != "Model Deployment"
            ]

            if not activity["target_skills"]:
                activity["target_skills"] = ["Python"]

    with pytest.raises(
        ValueError,
        match="address every identified skill gap",
    ):
        validate_sample(report)


def test_first_milestone_prioritizes_required_gaps():
    report = sample_report()

    report["roadmap"][0]["activities"] = [
        {
            "target_skills": ["Python"],
            "activity": "Review Python.",
            "completion_criterion": ("Complete a Python exercise."),
        }
    ]

    report["roadmap"][1]["activities"][0]["target_skills"].append("AWS")

    with pytest.raises(
        ValueError,
        match="at least one high-priority skill gap",
    ):
        validate_sample(report)


def test_empty_completion_criterion():
    report = sample_report()

    report["roadmap"][0]["activities"][0]["completion_criterion"] = " "

    with pytest.raises(ValidationError):
        validate_sample(report)


def test_calculated_priorities():
    report = validate_sample(sample_report())

    priorities = {
        assessment.skill: get_skill_priority(assessment) for assessment in report.skills
    }

    assert priorities == {
        "Python": "maintain",
        "Advanced SQL": "high",
        "AWS": "high",
        "Model Deployment": "medium",
    }


def test_skill_status_summary():
    report = validate_sample(sample_report())

    assert summarize_skill_statuses(report) == {
        "demonstrated": 1,
        "partial": 1,
        "not_documented": 2,
    }


def test_skill_priority_summary():
    report = validate_sample(sample_report())

    assert summarize_skill_priorities(report) == {
        "high": 2,
        "medium": 1,
        "maintain": 1,
    }


def test_roadmap_skill_name_normalization():
    report = sample_report()

    report["roadmap"][0]["activities"][0]["target_skills"] = [" ADVANCED SQL "]

    validated = validate_sample(report)

    assert len(validated.roadmap) == 3


def test_all_demonstrated_skills_are_accepted():
    report = sample_report()

    report["skills"] = [report["skills"][0]]

    for stage in report["roadmap"]:
        for activity in stage["activities"]:
            activity["target_skills"] = ["Python"]

    report["clarification_questions"] = []

    validated = validate_sample(report)

    assert summarize_skill_priorities(validated) == {
        "high": 0,
        "medium": 0,
        "maintain": 1,
    }
