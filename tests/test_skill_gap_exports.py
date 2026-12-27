"""Tests for skill gap analysis document exports."""

from io import BytesIO

import pytest

from docx import Document
from pypdf import PdfReader
from pydantic import ValidationError

from job_match_agent.skill_gap_demo import (
    load_saved_skill_gap_example,
)

from job_match_agent.skill_gap_exports import (
    build_skill_gap_report,
    create_skill_gap_pdf,
    create_skill_gap_docx,
)

EXPORTERS = (
    build_skill_gap_report,
    create_skill_gap_pdf,
    create_skill_gap_docx,
)


def extract_pdf_text(data):
    """Extract readable text from PDF bytes."""

    reader = PdfReader(BytesIO(data))

    return " ".join(
        " ".join(page.extract_text() or "" for page in reader.pages).split()
    )


def extract_docx_text(data):
    """Extract readable text from Word document bytes."""

    document = Document(BytesIO(data))

    return " ".join(
        " ".join(paragraph.text for paragraph in document.paragraphs).split()
    )


def export_text(
    report,
    format_name,
    *,
    is_demo=False,
):
    """Return readable content from an export."""

    if format_name == "markdown":
        text = build_skill_gap_report(
            report,
            is_demo=is_demo,
        )

        return text.replace("\\-", "-")

    if format_name == "pdf":
        return extract_pdf_text(
            create_skill_gap_pdf(
                report,
                is_demo=is_demo,
            )
        )

    return extract_docx_text(
        create_skill_gap_docx(
            report,
            is_demo=is_demo,
        )
    )


def test_markdown_report_structure():
    report = load_saved_skill_gap_example()

    markdown = build_skill_gap_report(report)

    assert markdown.startswith("# Skill Gap Analysis Report")

    assert "## Overall Guidance" in markdown

    assert "## Skill Assessment Summary" in markdown

    assert "## Development Priorities" in markdown

    assert "## Detailed Skill Assessments" in markdown

    assert "## 90-Day Development Roadmap" in markdown.replace("\\-", "-")

    assert "## Clarification Questions" in markdown

    assert "## Important Notice" in markdown


@pytest.mark.parametrize(
    "format_name",
    ["markdown", "pdf", "docx"],
)
def test_all_skills_and_milestones_are_exported(
    format_name,
):
    report = load_saved_skill_gap_example()

    text = export_text(
        report,
        format_name,
    )

    for assessment in report.skills:
        assert assessment.skill in text

        assert assessment.requirement_evidence in text

    assert "Total assessed skills: 4" in text

    assert "Demonstrated: 1" in text

    assert "Partially demonstrated: 1" in text

    assert "Not documented: 2" in text

    assert "High: 2" in text

    assert "Medium: 1" in text

    assert "Maintain: 1" in text

    for milestone in (
        "Days 1-30",
        "Days 31-60",
        "Days 61-90",
    ):
        assert milestone in text

    for stage in report.roadmap:
        for activity in stage.activities:
            assert activity.completion_criterion in text


@pytest.mark.parametrize(
    "format_name",
    ["markdown", "pdf", "docx"],
)
def test_fictional_demonstration_label(
    format_name,
):
    report = load_saved_skill_gap_example()

    text = export_text(
        report,
        format_name,
        is_demo=True,
    )

    assert "Manually authored fictional demonstration" in text

    assert "No OpenAI API request was made" in text


@pytest.mark.parametrize(
    "format_name",
    ["markdown", "pdf", "docx"],
)
def test_live_report_label(format_name):
    report = load_saved_skill_gap_example()

    text = export_text(
        report,
        format_name,
    )

    assert "AI-generated skill development guidance" in text

    assert "Manually authored fictional demonstration" not in text


def test_pdf_report_is_valid():
    report = load_saved_skill_gap_example()

    data = create_skill_gap_pdf(report)

    assert data.startswith(b"%PDF")

    reader = PdfReader(BytesIO(data))

    assert len(reader.pages) >= 1

    assert reader.metadata.title == "Skill Gap Analysis Report"

    assert "Page 1" in extract_pdf_text(data)

    assert "AI Skill Gap Analysis" in extract_pdf_text(data)


def test_docx_report_is_valid():
    report = load_saved_skill_gap_example()

    data = create_skill_gap_docx(report)

    document = Document(BytesIO(data))

    assert document.core_properties.title == "Skill Gap Analysis Report"

    assert any(
        paragraph.style.name.startswith("Heading") for paragraph in document.paragraphs
    )

    assert "90-Day Development Roadmap" in extract_docx_text(data)


@pytest.mark.parametrize(
    "exporter",
    EXPORTERS,
)
def test_incomplete_report_is_rejected(
    exporter,
):
    report = load_saved_skill_gap_example()

    report.roadmap.pop()

    with pytest.raises(ValidationError):
        exporter(report)


@pytest.mark.parametrize(
    "exporter",
    EXPORTERS,
)
def test_incorrect_roadmap_order_is_rejected(
    exporter,
):
    report = load_saved_skill_gap_example()

    report.roadmap[0], report.roadmap[1] = (
        report.roadmap[1],
        report.roadmap[0],
    )

    with pytest.raises(
        ValueError,
        match="chronological order",
    ):
        exporter(report)


@pytest.mark.parametrize(
    "format_name",
    ["pdf", "docx"],
)
def test_special_characters_are_preserved(
    format_name,
):
    report = load_saved_skill_gap_example()

    report.overall_guidance = "Review R&D workflows and <technical> documentation."

    text = export_text(
        report,
        format_name,
    )

    assert "R&D" in text

    assert "<technical>" in text


def test_markdown_protects_dynamic_markup():
    report = load_saved_skill_gap_example()

    report.overall_guidance = "<script>Review *technical* concepts.</script>"

    markdown = build_skill_gap_report(report)

    assert "<script>" not in markdown

    assert r"\*technical\*" in markdown


def test_unsupported_pdf_characters_allow_other_formats():
    report = load_saved_skill_gap_example()

    report.overall_guidance = "Review the following text: 中文."

    with pytest.raises(
        ValueError,
        match="PDF font",
    ):
        create_skill_gap_pdf(report)

    assert "中文" in build_skill_gap_report(report)

    data = create_skill_gap_docx(report)

    assert "中文" in extract_docx_text(data)


def test_long_report_supports_multiple_pages():
    report = load_saved_skill_gap_example()

    report.overall_guidance = (report.overall_guidance + " ") * 20

    data = create_skill_gap_pdf(report)

    reader = PdfReader(BytesIO(data))

    assert len(reader.pages) > 1

    assert "Important Notice" in extract_pdf_text(data)
