"""Tests for resume optimization report downloads."""

from io import BytesIO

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
