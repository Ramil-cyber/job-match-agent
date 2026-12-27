"""Fictional skill gap demonstration and offline quality evaluation."""

import json

from .skill_gap import (
    EXPECTED_MILESTONES,
    SkillGapReport,
    get_skill_priority,
    normalize_skill_name,
    normalize_whitespace,
    validate_skill_gap_report,
)

SAMPLE_RESUME = """
Candidate: Alex Morgan

Professional Experience
Data Analyst | Example Analytics

- Built Python dashboards for monthly business reporting.
- Used SQL to extract data from relational databases.
- Developed forecasting models that reduced forecast error by 12%.

Education
Bachelor of Science in Statistics

Technical Skills
Python, SQL, Tableau
""".strip()


SAMPLE_JOB_DESCRIPTION = """
Position: Data Analyst
Company: Cedar Retail

Required qualifications:
- Python programming.
- Advanced SQL query optimization.
- AWS cloud services.

Preferred qualifications:
- Machine learning model deployment.

Responsibilities:
- Develop analytical dashboards.
- Optimize database queries.
- Support cloud-based analytical workflows.
- Collaborate with technical and business stakeholders.
""".strip()


SAMPLE_REPORT = {
    "overall_guidance": (
        "Build on your documented Python and analytics experience. "
        "Prioritize advanced SQL query optimization and cloud "
        "fundamentals, while developing practical model deployment "
        "skills through affordable local projects. "
        "Clarify any relevant experience that may be missing "
        "from your resume before beginning the development roadmap."
    ),
    "skills": [
        {
            "skill": "Python",
            "importance": "required",
            "requirement_evidence": ("Python programming."),
            "status": "demonstrated",
            "resume_evidence": [
                "Built Python dashboards for monthly business reporting."
            ],
            "explanation": (
                "The resume documents practical Python dashboard "
                "development experience. Maintain and strengthen "
                "these skills through reproducible analytical projects."
            ),
        },
        {
            "skill": "Advanced SQL",
            "importance": "required",
            "requirement_evidence": ("Advanced SQL query optimization."),
            "status": "partial",
            "resume_evidence": ["Used SQL to extract data from relational databases."],
            "explanation": (
                "The resume documents SQL experience, but advanced "
                "query optimization, indexing, and execution-plan "
                "analysis are not explicitly demonstrated."
            ),
        },
        {
            "skill": "AWS",
            "importance": "required",
            "requirement_evidence": ("AWS cloud services."),
            "status": "not_documented",
            "resume_evidence": [],
            "explanation": (
                "AWS experience is not documented in the resume. "
                "This does not establish that the candidate lacks "
                "cloud experience. Additional clarification is needed."
            ),
        },
        {
            "skill": "Model Deployment",
            "importance": "preferred",
            "requirement_evidence": ("Machine learning model deployment."),
            "status": "not_documented",
            "resume_evidence": [],
            "explanation": (
                "The resume contains forecasting model development "
                "experience, but deployment of models into an "
                "application or production environment is not documented."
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
                        "Use a local PostgreSQL database to practice "
                        "indexes, execution plans, query optimization, "
                        "and efficient joins."
                    ),
                    "completion_criterion": (
                        "Complete five query optimization exercises "
                        "and document the execution plans before "
                        "and after each optimization."
                    ),
                },
                {
                    "target_skills": ["AWS"],
                    "activity": (
                        "Review official introductory AWS documentation "
                        "covering cloud computing, storage, access "
                        "management, and data services. Avoid provisioning "
                        "paid cloud infrastructure."
                    ),
                    "completion_criterion": (
                        "Prepare a written summary explaining three "
                        "relevant AWS services, their use cases, "
                        "and basic cost and security considerations."
                    ),
                },
            ],
        },
        {
            "milestone": "60_days",
            "objective": ("Apply technical knowledge through practical projects."),
            "activities": [
                {
                    "target_skills": [
                        "Python",
                        "Advanced SQL",
                    ],
                    "activity": (
                        "Develop a reproducible local analytics "
                        "pipeline using Python and PostgreSQL with "
                        "a public or synthetic dataset."
                    ),
                    "completion_criterion": (
                        "Complete one documented analytics project "
                        "with reproducible scripts, optimized queries, "
                        "and automated data validation checks."
                    ),
                },
                {
                    "target_skills": ["Model Deployment"],
                    "activity": (
                        "Train a simple machine learning model and "
                        "serve predictions through a local FastAPI "
                        "application."
                    ),
                    "completion_criterion": (
                        "Demonstrate a working local prediction "
                        "endpoint with input validation and automated "
                        "tests for valid and invalid requests."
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
                        "Design a possible cloud architecture for "
                        "the local model service. Document deployment, "
                        "monitoring, security, and cost considerations "
                        "without claiming that a cloud deployment "
                        "has already been completed."
                    ),
                    "completion_criterion": (
                        "Produce an architecture diagram, a deployment "
                        "plan, and a documented local demonstration "
                        "of the prediction service."
                    ),
                },
                {
                    "target_skills": [
                        "Python",
                        "Advanced SQL",
                    ],
                    "activity": (
                        "Review and improve the analytics pipeline, "
                        "document technical decisions, and prepare "
                        "a professional portfolio presentation."
                    ),
                    "completion_criterion": (
                        "Complete a project README, provide reproducible "
                        "execution instructions, and demonstrate the "
                        "pipeline using a suitable dataset."
                    ),
                },
            ],
        },
    ],
    "clarification_questions": [
        (
            "Have you used SQL execution plans or indexes "
            "to optimize database queries?"
        ),
        ("Have you used AWS in a professional, academic, " "or personal project?"),
        ("Have you deployed a trained machine learning " "model outside a notebook?"),
    ],
}


def load_saved_skill_gap_example() -> SkillGapReport:
    """Load and validate a manually authored fictional report."""

    return validate_skill_gap_report(
        json.dumps(
            SAMPLE_REPORT,
            ensure_ascii=False,
        ),
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
    )


def evaluate_saved_skill_gap_example(
    report: SkillGapReport,
) -> dict[str, bool]:
    """Evaluate selected properties of the fictional example."""

    try:
        validate_skill_gap_report(
            report.model_dump_json(),
            SAMPLE_RESUME,
            SAMPLE_JOB_DESCRIPTION,
        )

        valid_report = True

    except ValueError:
        valid_report = False

    assessments = {normalize_skill_name(item.skill): item for item in report.skills}

    python_skill = assessments.get("python")

    python_demonstrated = (
        python_skill is not None
        and python_skill.status == "demonstrated"
        and any(
            normalize_whitespace(evidence)
            == "Built Python dashboards for monthly business reporting."
            for evidence in python_skill.resume_evidence
        )
    )

    sql_skill = assessments.get("advanced sql")

    sql_partial = (
        sql_skill is not None
        and sql_skill.status == "partial"
        and any(
            normalize_whitespace(evidence)
            == "Used SQL to extract data from relational databases."
            for evidence in sql_skill.resume_evidence
        )
    )

    undocumented_skills = (
        "aws",
        "model deployment",
    )

    missing_evidence_preserved = all(
        name in assessments
        and assessments[name].status == "not_documented"
        and not assessments[name].resume_evidence
        for name in undocumented_skills
    )

    actual_priorities = {
        normalize_skill_name(item.skill): get_skill_priority(item)
        for item in report.skills
    }

    expected_priorities = {
        "python": "maintain",
        "advanced sql": "high",
        "aws": "high",
        "model deployment": "medium",
    }

    expected_gaps = {
        "advanced sql",
        "aws",
        "model deployment",
    }

    addressed_skills = {
        normalize_skill_name(name)
        for stage in report.roadmap
        for activity in stage.activities
        for name in activity.target_skills
    }

    first_stage_skills = {
        normalize_skill_name(name)
        for stage in report.roadmap
        if stage.milestone == "30_days"
        for activity in stage.activities
        for name in activity.target_skills
    }

    actual_milestones = tuple(stage.milestone for stage in report.roadmap)

    roadmap_prioritized = actual_milestones == EXPECTED_MILESTONES and bool(
        {"advanced sql", "aws"}.intersection(first_stage_skills)
    )

    return {
        "Report structure and source evidence are valid": (valid_report),
        "Python experience is correctly demonstrated": (python_demonstrated),
        "Advanced SQL is correctly assessed as partial": (sql_partial),
        "Undocumented AWS and deployment experience remain separate": (
            missing_evidence_preserved
        ),
        "Development priorities match expected values": (
            actual_priorities == expected_priorities
        ),
        "Every expected skill gap is addressed": (
            expected_gaps.issubset(addressed_skills)
        ),
        "Roadmap is chronological and prioritizes required gaps": (roadmap_prioritized),
    }
