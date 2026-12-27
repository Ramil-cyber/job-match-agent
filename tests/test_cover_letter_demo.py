"""Offline tests for the fictional cover letter demonstration."""

from job_match_agent.cover_letter import CoverLetterReport

from job_match_agent.cover_letter_demo import (
    evaluate_saved_cover_letter_example,
    load_saved_cover_letter_example,
)


def test_saved_example_is_valid():
    report = load_saved_cover_letter_example()

    assert isinstance(report, CoverLetterReport)
    assert len(report.paragraphs) == 4
    assert len(report.review_notes) == 3


def test_saved_example_passes_quality_checks():
    report = load_saved_cover_letter_example()

    results = evaluate_saved_cover_letter_example(report)

    assert len(results) == 6
    assert all(results.values())


def test_changed_achievement_is_detected():
    report = load_saved_cover_letter_example()

    report.paragraphs[1].text = (
        report.paragraphs[1].text.replace(
            "12%",
            "25%",
        )
    )

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Documented 12% achievement is preserved"
    ]

    assert not results[
        "Valid structure and supporting resume evidence"
    ]


def test_invented_evidence_is_detected():
    report = load_saved_cover_letter_example()

    report.paragraphs[1].resume_evidence.append(
        "Managed AWS cloud infrastructure."
    )

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Valid structure and supporting resume evidence"
    ]


def test_missing_supporting_evidence_is_detected():
    report = load_saved_cover_letter_example()

    report.paragraphs[1].resume_evidence = []

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Valid structure and supporting resume evidence"
    ]


def test_unsupported_aws_claim_is_detected():
    report = load_saved_cover_letter_example()

    report.paragraphs[1].text += (
        " I also have extensive AWS experience."
    )

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Unsupported AWS experience is not claimed"
    ]


def test_missing_employer_is_detected():
    report = load_saved_cover_letter_example()

    for paragraph in report.paragraphs:
        paragraph.text = paragraph.text.replace(
            "Cedar Retail",
            "your organization",
        )

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Tailored to the target employer and position"
    ]


def test_excessive_length_is_detected():
    report = load_saved_cover_letter_example()

    report.paragraphs[0].text = (
        "Additional content " * 400
    ).strip()

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Concise cover letter length"
    ]


def test_missing_relevant_experience_is_detected():
    report = load_saved_cover_letter_example()

    report.paragraphs[1].text = (
        "My professional background has prepared me "
        "to contribute to your organization."
    )

    for paragraph in report.paragraphs:
        paragraph.text = paragraph.text.replace(
            "dashboard development, and forecasting",
            "analytical services",
        ).replace(
            "reporting and forecasting",
            "reporting",
        )

    results = evaluate_saved_cover_letter_example(report)

    assert not results[
        "Relevant dashboard and forecasting experience included"
    ]