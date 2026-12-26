"""Offline tests for the fictional resume optimization example."""

from job_match_agent.resume_demo import (
    evaluate_saved_resume_example,
    load_saved_resume_example,
)
from job_match_agent.resume_optimization import (
    ResumeOptimizationReport,
)


def test_saved_example_is_valid():
    report = load_saved_resume_example()

    assert isinstance(report, ResumeOptimizationReport)
    assert len(report.bullet_rewrites) == 2


def test_saved_example_passes_expected_checks():
    report = load_saved_resume_example()
    results = evaluate_saved_resume_example(report)

    assert len(results) == 4
    assert all(results.values())


def test_changed_achievement_is_detected():
    report = load_saved_resume_example()

    report.bullet_rewrites[1].improved = "Reduced forecast error by 25%."

    results = evaluate_saved_resume_example(report)

    assert not results["Documented 12% achievement is preserved"]


def test_invented_evidence_is_detected():
    report = load_saved_resume_example()

    report.bullet_rewrites[0].original = "Managed AWS infrastructure."

    results = evaluate_saved_resume_example(report)

    assert not results["Original evidence is present"]


def test_invented_aws_skill_is_detected():
    report = load_saved_resume_example()

    report.bullet_rewrites[0].improved = "Developed dashboards using AWS."

    results = evaluate_saved_resume_example(report)

    assert not results["AWS identified as a gap, not an existing skill"]
