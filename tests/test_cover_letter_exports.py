"""Offline tests for professional cover letter exports."""

from io import BytesIO

import pytest

from docx import Document
from pypdf import PdfReader

from job_match_agent.cover_letter_demo import (
    load_saved_cover_letter_example,
)

from job_match_agent.cover_letter_exports import (
    build_cover_letter_markdown,
    create_cover_letter_docx,
    create_cover_letter_pdf,
    normalize_applicant_name,
)

APPLICANT_NAME = "Alex Morgan"


def test_markdown_export():
    report = load_saved_cover_letter_example()

    markdown = build_cover_letter_markdown(
        report,
        applicant_name=APPLICANT_NAME,
    )

    assert markdown.startswith("Dear Hiring Manager,")

    assert "Alex Morgan" in markdown
    assert "Cedar Retail" in markdown
    assert "12%" in markdown
    assert "Sincerely," in markdown

    # Internal review notes must not appear.
    assert "AWS" not in markdown
    assert "Review Notes" not in markdown

    for paragraph in report.paragraphs:
        assert paragraph.text in markdown


def test_pdf_export():
    report = load_saved_cover_letter_example()

    pdf = create_cover_letter_pdf(
        report,
        applicant_name=APPLICANT_NAME,
    )

    assert pdf.startswith(b"%PDF")

    reader = PdfReader(BytesIO(pdf))

    assert len(reader.pages) == 1

    assert reader.metadata.title == "Cover Letter"

    text = " ".join((reader.pages[0].extract_text() or "").split())

    assert "Dear Hiring Manager," in text
    assert "Alex Morgan" in text
    assert "Cedar Retail" in text
    assert "12%" in text
    assert "Sincerely," in text

    assert "AWS" not in text
    assert "Review Notes" not in text
    assert "Job Match Agent" not in text

    for paragraph in report.paragraphs:
        assert paragraph.text in text


def test_docx_export():
    report = load_saved_cover_letter_example()

    docx = create_cover_letter_docx(
        report,
        applicant_name=APPLICANT_NAME,
    )

    assert docx.startswith(b"PK")

    document = Document(BytesIO(docx))

    paragraphs = [paragraph.text for paragraph in document.paragraphs]

    assert paragraphs[0] == "Dear Hiring Manager,"
    assert paragraphs[-2] == "Sincerely,"
    assert paragraphs[-1] == APPLICANT_NAME

    for paragraph in report.paragraphs:
        assert paragraph.text in paragraphs

    text = "\n".join(paragraphs)

    assert "Cedar Retail" in text
    assert "12%" in text
    assert "AWS" not in text
    assert "Review Notes" not in text
    assert "Job Match Agent" not in text

    assert document.styles["Normal"].font.size.pt == 11

    assert document.styles["Normal"].font.bold is False


@pytest.mark.parametrize(
    "applicant_name, expected",
    [
        (
            "Alex Morgan",
            "Alex Morgan",
        ),
        (
            "  Alex   Morgan  ",
            "Alex Morgan",
        ),
        (
            "",
            "[Your name]",
        ),
    ],
)
def test_applicant_name_normalization(
    applicant_name,
    expected,
):
    assert normalize_applicant_name(applicant_name) == expected


def test_excessively_long_applicant_name_rejected():
    with pytest.raises(
        ValueError,
        match="applicant name",
    ):
        normalize_applicant_name("x" * 101)


@pytest.mark.parametrize(
    "export_function",
    [
        build_cover_letter_markdown,
        create_cover_letter_pdf,
        create_cover_letter_docx,
    ],
)
def test_overlong_letter_rejected(export_function):
    report = load_saved_cover_letter_example()

    report.paragraphs[0].text = "x" * 2401

    with pytest.raises(
        ValueError,
        match="character limit",
    ):
        export_function(report)


def test_long_letter_remains_one_page():
    report = load_saved_cover_letter_example()

    for paragraph in report.paragraphs:
        paragraph.text = (
            "Analytical reporting and forecasting " "support business decisions. "
        ) * 8

        paragraph.text = paragraph.text.strip()

    pdf = create_cover_letter_pdf(
        report,
        applicant_name=APPLICANT_NAME,
    )

    reader = PdfReader(BytesIO(pdf))

    assert len(reader.pages) == 1


def test_pdf_preserves_literal_special_characters():
    report = load_saved_cover_letter_example()

    report.paragraphs[0].text += " I value research & clear communication."

    pdf = create_cover_letter_pdf(
        report,
        applicant_name=APPLICANT_NAME,
    )

    reader = PdfReader(BytesIO(pdf))

    text = " ".join((reader.pages[0].extract_text() or "").split())

    assert "research & clear communication." in text


def test_unsupported_pdf_characters_rejected():
    report = load_saved_cover_letter_example()

    with pytest.raises(
        ValueError,
        match="cannot display",
    ):
        create_cover_letter_pdf(
            report,
            applicant_name="测试",
        )
