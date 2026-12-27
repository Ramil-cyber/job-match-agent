"""Tests for the fictional skill gap demonstration."""

import pytest

from job_match_agent.skill_gap import (
    SkillGapReport,
    summarize_skill_statuses,
    summarize_skill_priorities,
)

from job_match_agent.skill_gap_demo import (
    load_saved_skill_gap_example,
    evaluate_saved_skill_gap_example,
)


def test_saved_example_is_valid():
    report = load_saved_skill_gap_example()

    assert isinstance(
        report,
        SkillGapReport,
    )

    assert len(report.skills) == 4

    assert len(report.roadmap) == 3

    assert summarize_skill_statuses(report) == {
        "demonstrated": 1,
        "partial": 1,
        "not_documented": 2,
    }

    assert summarize_skill_priorities(report) == {
        "high": 2,
        "medium": 1,
        "maintain": 1,
    }


def test_saved_example_passes_all_checks():
    report = load_saved_skill_gap_example()

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert len(results) == 7

    assert all(results.values())


@pytest.mark.parametrize(
    "field,value",
    [
        (
            "resume_evidence",
            ["Deployed production machine learning models on AWS."],
        ),
        (
            "requirement_evidence",
            "Advanced Kubernetes administration.",
        ),
    ],
)
def test_unsupported_source_evidence_is_detected(
    field,
    value,
):
    report = load_saved_skill_gap_example()

    setattr(
        report.skills[0],
        field,
        value,
    )

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Report structure and source evidence are valid"
    ]


def test_incorrect_sql_assessment_is_detected():
    report = load_saved_skill_gap_example()

    report.skills[1].status = "demonstrated"

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Advanced SQL is correctly assessed as partial"
    ]


def test_missing_python_evidence_is_detected():
    report = load_saved_skill_gap_example()

    report.skills[0].resume_evidence = []

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Python experience is correctly demonstrated"
    ]

    assert not results[
        "Report structure and source evidence are valid"
    ]


def test_incorrect_aws_assessment_is_detected():
    report = load_saved_skill_gap_example()

    report.skills[2].status = "demonstrated"

    report.skills[2].resume_evidence = [
        "Technical Skills\nPython, SQL, Tableau"
    ]

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Undocumented AWS and deployment experience remain separate"
    ]


def test_incorrect_priority_is_detected():
    report = load_saved_skill_gap_example()

    report.skills[1].importance = "preferred"

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Development priorities match expected values"
    ]


def test_unaddressed_gap_is_detected():
    report = load_saved_skill_gap_example()

    for stage in report.roadmap:
        for activity in stage.activities:
            activity.target_skills = [
                name
                for name in activity.target_skills
                if name != "Model Deployment"
            ]

            if not activity.target_skills:
                activity.target_skills = ["Python"]

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Every expected skill gap is addressed"
    ]

    assert not results[
        "Report structure and source evidence are valid"
    ]


def test_required_gaps_must_be_prioritized():
    report = load_saved_skill_gap_example()

    for activity in report.roadmap[0].activities:
        activity.target_skills = ["Python"]

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Roadmap is chronological and prioritizes required gaps"
    ]


def test_incorrect_milestone_order_is_detected():
    report = load_saved_skill_gap_example()

    report.roadmap[0], report.roadmap[1] = (
        report.roadmap[1],
        report.roadmap[0],
    )

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Roadmap is chronological and prioritizes required gaps"
    ]

    assert not results[
        "Report structure and source evidence are valid"
    ]


def test_missing_completion_criterion_is_detected():
    report = load_saved_skill_gap_example()

    report.roadmap[0].activities[0].completion_criterion = ""

    results = evaluate_saved_skill_gap_example(
        report
    )

    assert not results[
        "Report structure and source evidence are valid"
    ]


def test_examples_are_loaded_independently():
    first_report = load_saved_skill_gap_example()

    first_report.skills[0].skill = "Changed skill"

    second_report = load_saved_skill_gap_example()

    assert second_report.skills[0].skill == "Python"
    