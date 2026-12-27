"""Tests for interview preparation document exports."""

from io import BytesIO

import pytest

from docx import Document
from pypdf import PdfReader
from pydantic import ValidationError

from job_match_agent.interview_demo import (
    load_saved_interview_example,
)

from job_match_agent.interview_exports import (
    build_interview_report,
    create_interview_preparation_pdf,
    create_interview_preparation_docx,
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


def export_text(report, format_name, *, is_demo=False):
    """Return readable content from an export."""

    if format_name == "markdown":
        return build_interview_report(
            report,
            is_demo=is_demo,
        )

    if format_name == "pdf":
        return extract_pdf_text(
            create_interview_preparation_pdf(
                report,
                is_demo=is_demo,
            )
        )

    return extract_docx_text(
        create_interview_preparation_docx(
            report,
            is_demo=is_demo,
        )
    )


def test_markdown_report_structure():
    report = load_saved_interview_example()

    markdown = build_interview_report(report)

    assert markdown.startswith("# Interview Preparation Report")

    assert "## Overall Preparation Guidance" in markdown

    assert "### Suggested Answer" in markdown

    assert "### STAR Framework" in markdown

    assert "### Supporting Resume Evidence" in markdown

    assert "## Preparation Recommendations" in markdown

    assert "## Important Notice" in markdown


@pytest.mark.parametrize(
    "format_name",
    ["markdown", "pdf", "docx"],
)
def test_all_questions_and_answers_are_exported(format_name):
    report = load_saved_interview_example()

    text = export_text(
        report,
        format_name,
    )

    for item in report.questions:
        assert item.question in text

        # Markdown escapes certain punctuation characters.
        if format_name != "markdown":
            assert item.suggested_answer in text

    assert "12%" in text
    assert "AWS" in text
    assert "STAR Framework" in text
    assert "Preparation Recommendations" in text


def test_pdf_report_is_valid():
    report = load_saved_interview_example()

    data = create_interview_preparation_pdf(report)

    assert data.startswith(b"%PDF")

    reader = PdfReader(BytesIO(data))

    assert len(reader.pages) >= 1

    assert reader.metadata.title == ("Interview Preparation Report")

    assert "Page 1" in extract_pdf_text(data)


def test_docx_report_is_valid():
    report = load_saved_interview_example()

    data = create_interview_preparation_docx(report)

    document = Document(BytesIO(data))

    assert document.core_properties.title == ("Interview Preparation Report")

    assert any(
        paragraph.style.name.startswith("Heading") for paragraph in document.paragraphs
    )

    assert "12%" in extract_docx_text(data)


@pytest.mark.parametrize(
    "format_name",
    ["markdown", "pdf", "docx"],
)
def test_fictional_demonstration_label(format_name):
    report = load_saved_interview_example()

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
    report = load_saved_interview_example()

    text = export_text(
        report,
        format_name,
    )

    if format_name == "markdown":
        text = text.replace("\\-", "-")

    assert "AI-generated interview preparation guidance" in text

    assert "fictional demonstration" not in text


@pytest.mark.parametrize(
    "exporter",
    [
        build_interview_report,
        create_interview_preparation_pdf,
        create_interview_preparation_docx,
    ],
)
def test_incomplete_report_is_rejected(exporter):
    report = load_saved_interview_example()

    report.questions.pop()

    with pytest.raises(ValidationError):
        exporter(report)


@pytest.mark.parametrize(
    "exporter",
    [
        build_interview_report,
        create_interview_preparation_pdf,
        create_interview_preparation_docx,
    ],
)
def test_invalid_category_distribution_is_rejected(exporter):
    report = load_saved_interview_example()

    report.questions[0].category = "hr"

    with pytest.raises(
        ValueError,
        match="category distribution",
    ):
        exporter(report)


@pytest.mark.parametrize(
    "format_name",
    ["pdf", "docx"],
)
def test_special_characters_are_preserved(format_name):
    report = load_saved_interview_example()

    report.overall_guidance = "Review R&D reporting and <technical> explanations."

    text = export_text(
        report,
        format_name,
    )

    assert "R&D" in text
    assert "<technical>" in text


def test_markdown_protects_dynamic_markup():
    report = load_saved_interview_example()

    report.overall_guidance = "<script>Review *technical* concepts.</script>"

    markdown = build_interview_report(report)

    assert "<script>" not in markdown

    assert r"\*technical\*" in markdown


def test_unsupported_pdf_characters_allow_other_formats():
    report = load_saved_interview_example()

    report.overall_guidance = "Review the following text: 中文."

    with pytest.raises(
        ValueError,
        match="PDF font",
    ):
        create_interview_preparation_pdf(report)

    assert "中文" in build_interview_report(report)

    docx_data = create_interview_preparation_docx(report)

    assert "中文" in extract_docx_text(docx_data)


def test_long_report_supports_multiple_pages():
    report = load_saved_interview_example()

    report.questions[0].suggested_answer = (
        report.questions[0].suggested_answer + " "
    ) * 20

    data = create_interview_preparation_pdf(report)

    reader = PdfReader(BytesIO(data))

    assert len(reader.pages) > 1

    assert "Important Notice" in extract_pdf_text(data)
