"""Professional cover letter exports in PDF, Word, and Markdown."""

import re
from html import escape
from io import BytesIO
from pathlib import Path

import reportlab

from docx import Document
from docx.shared import Inches, Pt

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from .cover_letter import (
    MAX_COVER_LETTER_CHARACTERS,
    MAX_COVER_LETTER_WORDS,
    CoverLetterReport,
)

PDF_FONT_NAME = "CoverLetterVera"
PAGE_MARGIN = 0.8 * inch

DEFAULT_SALUTATION = "Dear Hiring Manager,"
DEFAULT_CLOSING = "Sincerely,"
DEFAULT_APPLICANT_NAME = "[Your name]"

MAX_APPLICANT_NAME_CHARACTERS = 100


def normalize_applicant_name(
    applicant_name: str,
) -> str:
    """Prepare an optional applicant name for document export."""

    applicant_name = " ".join(applicant_name.split())

    if len(applicant_name) > MAX_APPLICANT_NAME_CHARACTERS:
        raise ValueError("The applicant name exceeds the character limit.")

    return applicant_name or DEFAULT_APPLICANT_NAME


def get_letter_paragraphs(
    report: CoverLetterReport,
) -> list[str]:
    """Extract and validate the employer-facing letter paragraphs."""

    validated = CoverLetterReport.model_validate_json(report.model_dump_json())

    paragraphs = [paragraph.text for paragraph in validated.paragraphs]

    if any("\n" in paragraph or "\r" in paragraph for paragraph in paragraphs):
        raise ValueError("Each cover letter paragraph must be a single paragraph.")

    body = "\n\n".join(paragraphs)

    if len(body.split()) > MAX_COVER_LETTER_WORDS:
        raise ValueError("The cover letter exceeds the word limit.")

    if len(body) > MAX_COVER_LETTER_CHARACTERS:
        raise ValueError("The cover letter exceeds the character limit.")

    return paragraphs


def escape_markdown(text: str) -> str:
    """Protect literal text from Markdown formatting."""

    return re.sub(
        r"([\\`*_{}\[\]<>#|!~])",
        r"\\\1",
        text,
    )


def build_cover_letter_markdown(
    report: CoverLetterReport,
    *,
    applicant_name: str = "",
) -> str:
    """Build a clean employer-facing Markdown cover letter."""

    paragraphs = get_letter_paragraphs(report)

    name = escape_markdown(normalize_applicant_name(applicant_name))

    sections = [
        DEFAULT_SALUTATION,
        *[escape_markdown(paragraph) for paragraph in paragraphs],
        f"{DEFAULT_CLOSING}\n\n{name}",
    ]

    return "\n\n".join(sections) + "\n"


def register_pdf_font() -> None:
    """Register a bundled TrueType font without adding dependencies."""

    if PDF_FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return

    font_path = Path(reportlab.__file__).resolve().parent / "fonts" / "Vera.ttf"

    if not font_path.is_file():
        raise RuntimeError("The bundled cover letter PDF font is unavailable.")

    pdfmetrics.registerFont(
        TTFont(
            PDF_FONT_NAME,
            str(font_path),
        )
    )


def validate_pdf_characters(text: str) -> None:
    """Reject unsupported glyphs rather than silently corrupting text."""

    font = pdfmetrics.getFont(PDF_FONT_NAME)

    unsupported = {
        character
        for character in text
        if not character.isspace() and ord(character) not in font.face.charToGlyph
    }

    if unsupported:
        raise ValueError(
            "The PDF font cannot display some characters. "
            "Please use the Word or Markdown export instead."
        )


def create_cover_letter_pdf(
    report: CoverLetterReport,
    *,
    applicant_name: str = "",
) -> bytes:
    """Generate an employer-facing, single-page cover letter PDF."""

    paragraphs = get_letter_paragraphs(report)

    name = normalize_applicant_name(applicant_name)

    letter_sections = [
        DEFAULT_SALUTATION,
        *paragraphs,
        DEFAULT_CLOSING,
        name,
    ]

    register_pdf_font()

    validate_pdf_characters("\n".join(letter_sections))

    page_width, page_height = LETTER

    available_width = page_width - 2 * PAGE_MARGIN

    available_height = page_height - 2 * PAGE_MARGIN

    # Try comfortable font sizes before declaring overflow.
    # Never silently create a second PDF page.
    for font_size in (11.0, 10.5, 10.0):

        style = ParagraphStyle(
            name="CoverLetterBody",
            fontName=PDF_FONT_NAME,
            fontSize=font_size,
            leading=font_size * 1.4,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#1F2937"),
            splitLongWords=True,
        )

        measured_sections = []

        for index, section in enumerate(letter_sections):

            paragraph = Paragraph(
                escape(section, quote=False),
                style,
            )

            _, height = paragraph.wrap(
                available_width,
                available_height,
            )

            if index == len(letter_sections) - 1:
                spacing = 0

            elif index == len(letter_sections) - 2:
                spacing = 4

            else:
                spacing = 12

            measured_sections.append(
                (
                    paragraph,
                    height,
                    spacing,
                )
            )

        total_height = sum(height + spacing for _, height, spacing in measured_sections)

        if total_height > available_height:
            continue

        buffer = BytesIO()

        pdf = canvas.Canvas(
            buffer,
            pagesize=LETTER,
            pageCompression=1,
        )

        pdf.setTitle("Cover Letter")
        pdf.setAuthor("")

        y_position = page_height - PAGE_MARGIN

        for (
            paragraph,
            height,
            spacing,
        ) in measured_sections:

            y_position -= height

            paragraph.drawOn(
                pdf,
                PAGE_MARGIN,
                y_position,
            )

            y_position -= spacing

        pdf.showPage()
        pdf.save()

        return buffer.getvalue()

    raise ValueError(
        "The cover letter cannot fit on one page "
        "with readable formatting. Please shorten the letter."
    )


def create_cover_letter_docx(
    report: CoverLetterReport,
    *,
    applicant_name: str = "",
) -> bytes:
    """Generate an editable Word cover letter."""

    paragraphs = get_letter_paragraphs(report)

    name = normalize_applicant_name(applicant_name)

    document = Document()

    section = document.sections[0]

    section.page_width = Inches(8.5)
    section.page_height = Inches(11)

    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal_style = document.styles["Normal"]

    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(11)
    normal_style.font.bold = False

    paragraph_format = normal_style.paragraph_format

    paragraph_format.space_before = Pt(0)
    paragraph_format.space_after = Pt(12)
    paragraph_format.line_spacing = 1.15
    paragraph_format.widow_control = True

    document.add_paragraph(DEFAULT_SALUTATION)

    for paragraph in paragraphs:
        document.add_paragraph(paragraph)

    closing = document.add_paragraph(DEFAULT_CLOSING)

    closing.paragraph_format.space_after = Pt(4)

    closing.paragraph_format.keep_with_next = True

    document.add_paragraph(name)

    document.core_properties.title = "Cover Letter"
    document.core_properties.author = ""
    document.core_properties.subject = ""

    buffer = BytesIO()

    document.save(buffer)

    return buffer.getvalue()
