"""Tests for the fictional interview preparation demonstration."""

from job_match_agent.interview_demo import (
    load_saved_interview_example,
    evaluate_saved_interview_example,
)

from job_match_agent.interview_preparation import (
    InterviewPreparationReport,
)


def test_saved_example_is_valid():
    report = load_saved_interview_example()

    assert isinstance(
        report,
        InterviewPreparationReport,
    )

    assert len(report.questions) == 6


def test_saved_example_passes_all_checks():
    report = load_saved_interview_example()

    results = evaluate_saved_interview_example(report)

    assert len(results) == 7
    assert all(results.values())


def test_unsupported_evidence_is_detected():
    report = load_saved_interview_example()

    report.questions[0].resume_evidence = [
        "Deployed production machine learning models on AWS."
    ]

    results = evaluate_saved_interview_example(report)

    assert not results["Report structure and source evidence are valid"]


def test_changed_numerical_claim_is_detected():
    report = load_saved_interview_example()

    report.questions[2].suggested_answer = "I reduced forecast error by 25%."

    results = evaluate_saved_interview_example(report)

    assert not results["Report structure and source evidence are valid"]

    assert not results["Documented 12% achievement is preserved"]


def test_missing_documented_achievement_is_detected():
    report = load_saved_interview_example()

    report.questions[2].suggested_answer = "I developed forecasting models."

    results = evaluate_saved_interview_example(report)

    assert not results["Documented 12% achievement is preserved"]


def test_duplicate_question_is_detected():
    report = load_saved_interview_example()

    report.questions[1].question = report.questions[0].question

    results = evaluate_saved_interview_example(report)

    assert not results["Report structure and source evidence are valid"]


def test_incorrect_category_distribution_is_detected():
    report = load_saved_interview_example()

    report.questions[0].category = "hr"

    results = evaluate_saved_interview_example(report)

    assert not results["Required interview categories are present"]


def test_missing_dashboard_evidence_is_detected():
    report = load_saved_interview_example()

    report.questions[0].resume_evidence = ["Data Analyst | Example Analytics"]

    results = evaluate_saved_interview_example(report)

    assert not results["Documented dashboard experience is represented"]


def test_missing_star_framework_is_detected():
    report = load_saved_interview_example()

    report.questions[2].star_framework = None

    results = evaluate_saved_interview_example(report)

    assert not results["Forecasting STAR example matches expected evidence"]


def test_changed_star_result_is_detected():
    report = load_saved_interview_example()

    report.questions[2].star_framework.result = "Reduced forecast error by 50%."

    results = evaluate_saved_interview_example(report)

    assert not results["Report structure and source evidence are valid"]

    assert not results["Forecasting STAR example matches expected evidence"]


def test_missing_conceptual_answer_is_detected():
    report = load_saved_interview_example()

    report.questions[1].answer_mode = "clarification"

    results = evaluate_saved_interview_example(report)

    assert not results["A conceptual technical answer is provided"]


def test_aws_clarification_is_detected():
    report = load_saved_interview_example()

    report.questions[5].suggested_answer = (
        "I have professional AWS deployment experience."
    )

    results = evaluate_saved_interview_example(report)

    assert not results["AWS is addressed as a clarification question"]


def test_each_example_is_loaded_independently():
    first_report = load_saved_interview_example()

    first_report.questions[0].question = "Changed question"

    second_report = load_saved_interview_example()

    assert second_report.questions[0].question != first_report.questions[0].question
