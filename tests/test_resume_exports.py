"""Tests for resume optimization report downloads."""

from io import BytesIO

import pytest
from pypdf import PdfReader

from job_match_agent.resume_demo import load_saved_resume_example
from job_match_agent.resume_exports import (
    build_resume_report,
    create_resume_optimization_pdf,
)


def test_markdown_report():
    report = load_saved_resume_example()

    markdown = build_resume_report(
        report,
        is_demo=True,
    )

    assert "# Resume Optimization Report" in markdown
    assert "Suggested Bullet Rewrites" in markdown
    assert "12%" in markdown
    assert "AWS" in markdown
    assert "fictional demonstration" in markdown


def test_live_report_label():
    report = load_saved_resume_example()

    markdown = build_resume_report(report)

    assert "AI-generated resume recommendations" in markdown
    assert "fictional demonstration" not in markdown


def test_pdf_report():
    report = load_saved_resume_example()

    pdf = create_resume_optimization_pdf(
        report,
        is_demo=True,
    )

    assert pdf.startswith(b"%PDF")

    reader = PdfReader(BytesIO(pdf))

    assert len(reader.pages) >= 1
    assert reader.metadata.title == "Resume Optimization Report"

    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert "Resume Optimization Report" in text
    assert "12%" in text


@pytest.mark.parametrize("is_demo", [False, True])
def test_markdown_report_without_rewrites(is_demo):
    report = load_saved_resume_example()

    report = report.model_copy(update={"bullet_rewrites": []})

    markdown = build_resume_report(
        report,
        is_demo=is_demo,
    )

    assert "Suggested Bullet Rewrites" in markdown
    assert "No bullet rewrites recommended." in markdown
    assert "Overall Feedback" in markdown
    assert "Resume Strengths" in markdown
    assert "Recommended Improvements" in markdown
    assert "Keyword Gaps" in markdown
    assert "Clarification Questions" in markdown
    assert "Improvement 1" not in markdown

    if is_demo:
        assert "fictional demonstration" in markdown
    else:
        assert "AI-generated resume recommendations" in markdown


@pytest.mark.parametrize("is_demo", [False, True])
def test_pdf_report_without_rewrites(is_demo):
    report = load_saved_resume_example()

    report = report.model_copy(update={"bullet_rewrites": []})

    pdf = create_resume_optimization_pdf(
        report,
        is_demo=is_demo,
    )

    assert pdf.startswith(b"%PDF")

    reader = PdfReader(BytesIO(pdf))

    assert len(reader.pages) >= 1
    assert reader.metadata.title == "Resume Optimization Report"

    text = " ".join(
        " ".join(page.extract_text() or "" for page in reader.pages).split()
    )

    assert "No bullet rewrites recommended." in text
    assert "Overall Feedback" in text
    assert "Resume Strengths" in text
    assert "Recommended Improvements" in text
    assert "Keyword Gaps" in text
    assert "Clarification Questions" in text
    assert "Improvement 1" not in text

    if is_demo:
        assert "fictional demonstration" in text
    else:
        assert "AI-generated resume recommendations" in text
